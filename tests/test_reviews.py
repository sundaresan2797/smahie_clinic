"""Patient reviews section on the home page and the doctor page."""

from __future__ import annotations

import dataclasses
import json
import re
from html import escape, unescape

import pytest

from app.content.clinic import CLINIC
from app.content.site import REVIEWS

NAMES = ("Abinaya P.", "James T.", "Thamizh A.", "Deepa A.", "Kishore M.")


def _section(html: str) -> str:
    start = html.index('<section class="reviews"')
    return html[start : html.index("</section>", start)]


@pytest.mark.parametrize("path", ["/", "/doctor"])
def test_reviews_section_shows_all_five_reviews(client, path):
    section = unescape(_section(client.get(path).text))
    assert "Trusted by Patients & <em>Families</em>" in section
    assert section.count("data-review>") == 5
    for review in REVIEWS:
        assert f'<p class="review-card__highlight">{review.highlight}</p>' in section
        for paragraph in review.text:
            assert f"<p>{paragraph}</p>" in section  # full text; a long review scrolls inside its card
        assert f'<strong class="review-card__name">{review.name}</strong>' in section
        assert f'<span class="review-card__meta">{review.treatment}</span>' in section
    assert section.count('<span class="review-card__source">Google review</span>') == 5


def test_reviews_sit_between_gallery_and_faq_on_home(client):
    html = client.get("/").text
    assert html.index('class="gallery-home"') < html.index('class="reviews"') < html.index('class="faq-home"')


def test_reviews_not_on_other_pages(client):
    for path in ("/about", "/contact", "/gallery"):
        assert 'class="reviews"' not in client.get(path).text


def test_reviewers_shown_by_first_name_and_initial(client):
    assert tuple(r.name for r in REVIEWS) == NAMES
    html = client.get("/").text.lower()
    for full_name in ("abinaya panneer", "panneer", "arumugam", "thamizh arasi", "t. james"):
        assert full_name not in html


def test_reviews_keep_their_words_with_spelling_corrected():
    text = " ".join(p for r in REVIEWS for p in r.text)
    for typo in ("pian", "aslo", "veterbroplasty", "follow his advise", "Dr.Arun"):
        assert typo not in text
    assert "vertebroplasty" in text and "follow his advice" in text and "🙏" in text


@pytest.mark.parametrize("review", REVIEWS, ids=lambda r: r.name)
def test_highlight_is_quoted_from_the_review(review):
    assert review.highlight in " ".join(review.text)


def test_read_all_reviews_on_google_link(client):
    section = _section(client.get("/").text)
    assert CLINIC.reviews_link == CLINIC.map_link  # the clinic's Google listing
    assert f'href="{escape(CLINIC.reviews_link)}" target="_blank" rel="noopener">Read all reviews on Google' in section


def test_direct_google_reviews_link_can_be_set():
    url = "https://search.google.com/local/reviews?placeid=example"
    assert dataclasses.replace(CLINIC, google_reviews_url=url).reviews_link == url


def test_reviews_note_and_controls(client):
    section = _section(client.get("/").text)
    assert "Shared by patients and their families on Google. Every patient is different, and results vary." in section
    # Reviews scroll inside their cards instead of opening with "Read more".
    assert "Read more" not in section
    # The arrows are shown by JavaScript; without it every review is shown in full.
    assert 'class="reviews__controls" data-reviews-controls hidden>' in section


@pytest.mark.parametrize("path", ["/", "/doctor"])
def test_five_stars_on_every_card_and_in_the_summary(client, path):
    assert all(r.rating == 5 for r in REVIEWS)
    section = _section(client.get(path).text)
    summary = section[
        section.index('<div class="reviews__summary">') : section.index("</div>", section.index("reviews__summary"))
    ]
    assert 'aria-label="Rated 5 out of 5"' in summary
    assert "<strong>5-star reviews</strong> on Google" in summary
    assert section.count('role="img" aria-label="Rated 5 out of 5"') == 6  # summary + five cards
    assert section.count('href="#i-star"') == 30
    assert "is-empty" not in section


def test_summary_only_when_every_review_is_five_star(client, monkeypatch):
    mixed = (dataclasses.replace(REVIEWS[0], rating=4), *REVIEWS[1:])
    monkeypatch.setattr("app.routers.pages.REVIEWS", mixed)
    section = _section(client.get("/").text)
    assert "reviews__summary" not in section and "5-star reviews" not in section
    assert section.count('aria-label="Rated 4 out of 5"') == 1
    assert section.count("stars__star is-empty") == 1


def test_no_stars_without_ratings(client, monkeypatch):
    monkeypatch.setattr("app.routers.pages.REVIEWS", tuple(dataclasses.replace(r, rating=None) for r in REVIEWS))
    section = _section(client.get("/").text)
    assert 'class="stars' not in section and "reviews__summary" not in section


def test_no_review_structured_data(client):
    # Google ignores reviews a business publishes about itself, so none are marked up.
    for path in ("/", "/doctor"):
        html = client.get(path).text
        for block in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S):
            data = json.dumps(json.loads(block))
            assert '"Review"' not in data and "aggregateRating" not in data
