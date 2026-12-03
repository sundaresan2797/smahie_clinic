"""Doctor details (registration, languages, hospitals) and the gallery photographs."""

from __future__ import annotations

import json
import re
from html import unescape
from pathlib import Path

import pytest

from app.content.clinic import DOCTOR
from app.content.site import GALLERY
from app.core.config import STATIC_DIR
from app.core.templating import and_join

ROOT = Path(__file__).resolve().parent.parent
HOSPITALS = ("Apollo Speciality Hospital, OMR", "Apollo Spectra, MRC Nagar", "Apollo Clinic, Velachery")
HOSPITALS_SENTENCE = "Apollo Speciality Hospital, OMR; Apollo Spectra, MRC Nagar; and Apollo Clinic, Velachery"


def _jsonld(html: str) -> list[dict]:
    return [json.loads(m) for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)]


# --------------------------------------------------------------------------- doctor details
def test_doctor_page_shows_registration_languages_and_hospitals(client):
    html = client.get("/doctor").text
    assert "TNMC Reg. No. 109392" in html
    assert "Tamil Nadu Medical Council" in html
    assert "<dd>Tamil, English, Malayalam</dd>" in html
    assert "<dt>Also consults at</dt>" in html
    for hospital in HOSPITALS:
        assert f"<span>{hospital}</span>" in html


def test_doctor_page_shows_the_doctors_own_profile(client):
    html = unescape(client.get("/doctor").text)
    assert (
        '<p class="profile-hero__headline" data-anim="up">'
        "Expertise in Advanced Orthopaedic Care, Joint Replacement & Trauma Surgery</p>"
    ) in html
    assert "<dt>Experience</dt><dd>10 years</dd>" in html
    assert (
        "<p>Dr. Arun Selvan R is an experienced Consultant Orthopaedic Surgeon with 10 years of professional "
        "experience in orthopaedic care. Currently practising at Apollo Speciality Hospital, OMR and MRC Nagar, "
        "Chennai, he specialises in complex trauma management, fracture fixation, hip and knee replacement "
        "surgeries, spine-related surgical management, and comprehensive musculoskeletal care.</p>"
    ) in html
    assert (
        "<p>He is committed to providing evidence-based, personalised treatment focused on restoring mobility, "
        "improving function, and enhancing patients' quality of life.</p>"
    ) in html
    # The earlier generic text has been replaced.
    assert "Consultations focus on understanding your concerns" not in html
    meta = re.search(r'<meta name="description" content="([^"]*)"', html).group(1)
    assert meta.endswith("Expertise in Advanced Orthopaedic Care, Joint Replacement & Trauma Surgery.")


def test_confirmed_details_leave_the_pending_list(client):
    assert DOCTOR.pending_items == []
    html = client.get("/doctor").text
    for confirmed in ("Medical council registration number", "Languages spoken", "Current hospital affiliations"):
        assert confirmed not in html
    assert "Current hospital affiliations" not in client.get("/about").text


def test_about_page_mentions_languages_registration_and_hospitals(client):
    html = client.get("/about").text
    assert "Consultant Orthopaedic Surgeon, in Tamil, English or Malayalam." in html
    assert (
        "Dr. Arun Selvan R is registered with the Tamil Nadu Medical Council (TNMC Reg. No. 109392) "
        f"and also consults at {HOSPITALS_SENTENCE}."
    ) in html


def test_home_shows_registration_and_languages(client):
    html = client.get("/").text
    assert '<span class="doctor-quals__reg">TNMC Reg. No. 109392</span>' in html
    assert "<dt>Languages</dt><dd>Tamil, English, Malayalam</dd>" in html


def _visible(html: str) -> str:
    return re.sub(r"<script.*?</script>", "", html, flags=re.S)


def test_home_doctor_section(client):
    html = unescape(client.get("/").text)
    section = html[
        html.index('<section class="doctor-feature"') : html.index("</section>", html.index("doctor-feature"))
    ]
    assert (
        '<p class="doctor-headline" data-anim="up">'
        "Expertise in Advanced Orthopaedic Care, Joint Replacement & Trauma Surgery</p>"
    ) in section
    assert (
        "10 years of experience in complex trauma, fracture fixation, hip and knee replacement, and "
        "spine-related surgical care. He sees patients at SMAHIE ORTHO CARE, Perungudi."
    ) in section
    for tag in ("Trauma & Fractures", "Hip & Knee Replacement", "Spine Care"):
        assert f"<li>{tag}</li>" in section
    dts = re.findall(r"<dt>([^<]+)</dt>", section)
    assert dts == ["Experience", "Qualifications", "Languages"]  # hours are shown elsewhere on the page
    assert "<strong>Apollo Speciality Hospital, OMR</strong>" in section
    assert "<strong>Apollo Spectra, MRC Nagar</strong>" in section
    assert "View Full Profile" in section


def test_velachery_not_on_home_page_but_on_doctor_page(client):
    assert "Velachery" not in _visible(client.get("/").text)
    assert "<span>Apollo Clinic, Velachery</span>" in client.get("/doctor").text


@pytest.mark.parametrize("path", ["/", "/doctor"])
def test_pages_use_the_new_portrait(client, path):
    html = client.get(path).text
    assert "portrait-1000.avif" in html and "portrait-1122" not in html
    assert 'width="1000" height="1250" alt="Dr. Arun Selvan R, Consultant Orthopaedic Surgeon, in a navy blazer' in html


def test_portrait_files_are_4_by_5():
    image = pytest.importorskip("PIL.Image")
    folder = STATIC_DIR / "images" / "doctor"
    assert sorted(p.name for p in folder.glob("portrait-*")) == sorted(
        [f"portrait-{w}.{ext}" for w in (480, 800, 1000) for ext in ("avif", "webp")] + ["portrait-800.jpg"]
    )
    for width in (480, 800, 1000):
        with image.open(folder / f"portrait-{width}.webp") as im:
            assert im.size == (width, width * 5 // 4)


def test_hero_badge_shows_qualification_and_experience(client):
    html = unescape(client.get("/").text)
    assert '<span class="hero__badge-meta">MS (Ortho) · 10 years\' experience</span>' in html


def test_physician_structured_data(client):
    physician = next(b for b in _jsonld(client.get("/doctor").text) if b["@type"] == "IndividualPhysician")
    assert physician["identifier"] == {
        "@type": "PropertyValue",
        "propertyID": "Tamil Nadu Medical Council registration number",
        "value": "109392",
    }
    assert physician["knowsLanguage"] == ["Tamil", "English", "Malayalam"]
    assert physician["hospitalAffiliation"] == [{"@type": "Hospital", "name": h} for h in HOSPITALS]


@pytest.mark.parametrize(
    ("items", "word", "expected"),
    [
        ((), "and", ""),
        (("Tamil",), "and", "Tamil"),
        (("Tamil", "English"), "or", "Tamil or English"),
        (("Tamil", "English", "Malayalam"), "and", "Tamil, English and Malayalam"),
        (HOSPITALS, "and", HOSPITALS_SENTENCE),
    ],
)
def test_and_join(items, word, expected):
    assert and_join(items, word) == expected


# --------------------------------------------------------------------------- gallery
def test_gallery_shows_the_five_photographs(client):
    html = client.get("/gallery").text
    assert html.count("data-gallery-item ") == 5
    assert "Photo coming soon" not in html
    for item in GALLERY:
        assert f'alt="{item.alt}"' in html
        assert f'data-title="{item.title}"' in html
    assert html.count('data-focus="left"') == 1
    assert "gallery/operating-theatre-960.avif" in html  # full size in the lightbox


def test_home_gallery_shows_the_same_photographs(client):
    html = client.get("/").text
    assert html.count("data-gallery-item ") == 5
    assert "A Closer <em>Look</em>" in html


def test_clinic_photographs_listed_as_still_needed(client, review_client):
    assert "Photographs of the clinic: entrance, reception" in review_client.get("/gallery").text
    assert "Photographs of the clinic" not in client.get("/gallery").text


def test_gallery_layout_fills_the_grid():
    assert [item.layout for item in GALLERY] == ["tall", "standard", "standard", "standard", "standard"]


@pytest.mark.parametrize("item", GALLERY, ids=lambda i: i.key)
def test_gallery_image_files_exist_and_match_sizes(item):
    image = pytest.importorskip("PIL.Image")
    base = STATIC_DIR / "images" / item.image
    for width in item.sizes:
        for ext in ("avif", "webp"):
            assert Path(f"{base}-{width}.{ext}").is_file()
    assert Path(f"{base}-800.jpg").is_file()
    with image.open(f"{base}-{item.sizes[-1]}.webp") as im:
        assert im.size == (item.width, item.height)


def test_gallery_image_is_served(client):
    r = client.get("/static/images/gallery/operating-theatre-800.jpg")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/jpeg"


def test_original_photos_are_kept_out_of_deployments():
    assert "app/static/images/gallary/" in (ROOT / ".vercelignore").read_text().splitlines()
    assert "app/static/images/gallary" in (ROOT / ".dockerignore").read_text().splitlines()
