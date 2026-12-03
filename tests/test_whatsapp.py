"""WhatsApp follow-ups after appointment requests and general questions."""

from __future__ import annotations

import dataclasses
from urllib.parse import parse_qs, urlsplit

import pytest

from app.content.clinic import CLINIC

WA_LINK = 'href="https://wa.me/919445489809?text='


def test_success_panel_has_whatsapp_button(client):
    html = client.get("/appointment").text
    assert 'data-whatsapp="919445489809"' in html
    assert WA_LINK in html
    assert 'target="_blank" rel="noopener"' in html


def test_form_tells_patient_whatsapp_will_open(client):
    html = client.get("/appointment").text
    assert 'class="form-submit__note js-only" data-whatsapp-hint' in html
    assert "After you send this, WhatsApp opens with your details filled in" in html
    # Where Back returns to after WhatsApp opens (the same page the no-JS form ends on).
    assert 'data-success-url="/appointment/received"' in html


def test_received_page_has_whatsapp_button_with_general_message(client):
    html = client.get("/appointment/received").text
    start = html.index(WA_LINK) + len('href="')
    url = html[start : html.index('"', start)].replace("&amp;", "&")
    text = parse_qs(urlsplit(url).query)["text"][0]
    assert text == "Hello SMAHIE ORTHO CARE, I have just sent an appointment request on your website."


def test_contact_confirmation_has_whatsapp_follow_up(client):
    html = client.get("/contact?sent=1").text
    start = html.index(WA_LINK) + len('href="')
    url = html[start : html.index('"', start)]
    assert parse_qs(urlsplit(url).query)["text"] == [
        "Hello SMAHIE ORTHO CARE, I have just sent a general question on your website."
    ]


def test_whatsapp_number_is_listed_for_confirmation(review_client):
    assert "Confirm the WhatsApp number" in review_client.get("/contact").text


@pytest.mark.parametrize("path", ["/appointment", "/appointment/received", "/contact", "/contact?sent=1"])
def test_button_hidden_when_no_whatsapp_number(client, monkeypatch, path):
    monkeypatch.setattr("app.core.templating.CLINIC", dataclasses.replace(CLINIC, whatsapp_e164=None))
    html = client.get(path).text
    assert "wa.me" not in html and "Send on WhatsApp" not in html
    assert "data-whatsapp-hint" not in html


def test_whatsapp_digits():
    assert CLINIC.whatsapp_digits == "919445489809"
    assert dataclasses.replace(CLINIC, whatsapp_e164=None).whatsapp_digits is None
