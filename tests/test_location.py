"""Clinic address, directions links and the click-to-load Google map."""

from __future__ import annotations

import pytest

from app.content.clinic import CLINIC

ADDRESS = "4th Cross St, Phase-1, Thirumalai Nagar Annexe, Perungudi, Chennai, Tamil Nadu 600096"
QUERY = (
    "SMAHIE+ORTHO+CARE%2C+4th+Cross+St%2C+Phase-1%2C+Thirumalai+Nagar+Annexe%2C+"
    "Perungudi%2C+Chennai%2C+Tamil+Nadu+600096"
)
PAGES_WITH_MAP = ["/", "/about", "/doctor", "/contact"]


def test_full_address_and_links():
    assert CLINIC.full_address == ADDRESS
    assert CLINIC.directions_url == f"https://www.google.com/maps/dir/?api=1&destination={QUERY}"
    assert CLINIC.map_link == f"https://www.google.com/maps/search/?api=1&query={QUERY}"
    assert CLINIC.map_embed_url == f"https://www.google.com/maps?q={QUERY}&output=embed"


@pytest.mark.parametrize("path", PAGES_WITH_MAP)
def test_contact_cards_show_address_directions_and_map_button(client, path):
    html = client.get(path).text
    assert (
        '<address class="contact-card__value">4th Cross St, Phase-1, Thirumalai Nagar Annexe,<br>'
        "Perungudi, Chennai,<br>Tamil Nadu 600096</address>"
    ) in html
    assert f'href="https://www.google.com/maps/dir/?api=1&amp;destination={QUERY}"' in html
    assert "Please call the clinic for directions." not in html
    assert "Illustration only" not in html
    # The map button carries the embed address, but no map is loaded with the page.
    assert "data-map-panel" in html
    assert f'data-map-src="https://www.google.com/maps?q={QUERY}&amp;output=embed"' in html
    assert "<iframe" not in html


def test_footer_shows_street_address(client):
    html = client.get("/faq").text
    assert "4th Cross St, Phase-1, Thirumalai Nagar Annexe,<br>Perungudi, Chennai 600096" in html


def test_faq_gives_the_address(client):
    assert f"SMAHIE ORTHO CARE is at {ADDRESS}." in client.get("/faq").text


def test_privacy_policy_explains_the_map(client):
    html = client.get("/privacy").text
    assert f"operated by SMAHIE ORTHO CARE, {ADDRESS}, India." in html
    assert "Our pages do not load Google Maps by themselves." in html


def test_csp_allows_only_google_frames(client):
    csp = client.get("/contact").headers["content-security-policy"]
    assert "frame-src https://www.google.com;" in csp
    assert "frame-ancestors 'none'" in csp


def test_address_and_map_no_longer_pending(client):
    assert "Full street address and PIN code" not in CLINIC.pending_items
    assert not [i for i in CLINIC.pending_items if "Maps" in i]
    html = client.get("/contact").text
    assert "Full street address" not in html
    assert "Full address &amp; map link to be confirmed" not in html
