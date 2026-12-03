"""End-to-end browser tests (Playwright). Run with:  pytest -m browser"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.browser

PAGES = [
    "/",
    "/about",
    "/doctor",
    "/services",
    "/services/back-and-spine-concerns",
    "/appointment",
    "/gallery",
    "/faq",
    "/contact",
    "/privacy",
    "/terms",
]


@pytest.mark.parametrize("path", PAGES)
def test_pages_load_without_js_errors(page: Page, live_server, console_errors, path):
    page.goto(live_server + path, wait_until="networkidle")
    expect(page.locator("h1")).to_be_visible(timeout=6000)
    page.wait_for_timeout(500)
    assert console_errors == []


def test_desktop_navigation_and_services_dropdown(page: Page, live_server):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(live_server + "/", wait_until="networkidle")
    nav = page.get_by_role("navigation", name="Main")
    expect(nav.get_by_role("link", name="About")).to_be_visible(timeout=6000)
    nav.get_by_role("button", name="Services").click()
    menu = page.locator(".services-menu")
    expect(menu).to_be_visible()
    expect(menu.locator(".services-menu__item")).to_have_count(6)
    menu.get_by_role("link", name=re.compile("Knee and Hip Concerns")).click()
    expect(page).to_have_url(re.compile(r"/services/knee-and-hip-concerns$"))
    expect(page.locator("h1")).to_contain_text("Knee and Hip Concerns")


def test_header_becomes_solid_on_scroll(page: Page, live_server):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(live_server + "/about", wait_until="networkidle")
    header = page.locator("[data-header]")
    expect(header).not_to_have_class(re.compile("is-scrolled"))
    page.mouse.wheel(0, 600)
    expect(header).to_have_class(re.compile("is-scrolled"))


def test_mobile_menu_opens_and_closes(page: Page, live_server):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(live_server + "/", wait_until="networkidle")
    page.get_by_role("button", name="Open menu").click()
    panel = page.locator("#mobileNav")
    expect(panel).to_be_visible()
    expect(panel.get_by_role("link", name=re.compile("Gallery"))).to_be_visible()
    # Focus moves into the dialog once it has opened (focus trap), then Esc closes it.
    expect(panel).to_be_focused()
    page.keyboard.press("Escape")
    expect(panel).to_be_hidden()
    expect(page.get_by_role("button", name="Open menu")).to_be_focused()


@pytest.mark.parametrize(("path", "width"), [("/", 1200), ("/contact", 1440), ("/", 390)])
def test_reviews_navigation_opens_homepage_section(page: Page, live_server, path, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(live_server + path, wait_until="networkidle")
    nav = page.get_by_role("navigation", name="Main", exact=True)
    if width < 1200:
        page.get_by_role("button", name="Open menu").click()
        nav = page.get_by_role("navigation", name="Mobile")
    nav.get_by_role("link", name="Reviews").click()
    expect(page).to_have_url(live_server + "/#reviews")
    expect(page.locator("#mobileNav")).to_be_hidden()
    if width >= 1200:
        expect(page.locator("[data-story]")).to_have_class(re.compile(r"\bis-pinned\b"))
    expect(page.locator("#reviews-title")).to_be_in_viewport(ratio=1)


@pytest.mark.parametrize("path", ["/", "/appointment", "/doctor", "/contact", "/services/joint-pain-evaluation"])
def test_no_horizontal_overflow_on_small_phones(page: Page, live_server, path):
    page.set_viewport_size({"width": 320, "height": 640})
    page.goto(live_server + path, wait_until="networkidle")
    width = page.evaluate("document.documentElement.scrollWidth")
    assert width <= 320, f"{path} overflows horizontally ({width}px)"


def test_skip_link_moves_focus_to_main(page: Page, live_server):
    page.goto(live_server + "/about", wait_until="networkidle")
    page.keyboard.press("Tab")
    skip = page.get_by_role("link", name="Skip to main content")
    expect(skip).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("main#main")).to_be_focused()


def test_appointment_form_client_validation(page: Page, live_server):
    page.goto(live_server + "/appointment", wait_until="networkidle")
    page.get_by_role("button", name="Send Appointment Request").click()
    expect(page.locator("#full_name-error")).to_contain_text("full name")
    expect(page.locator("#phone-error")).to_contain_text("mobile number")
    expect(page.locator("#consent-error")).to_contain_text("privacy notice")
    expect(page.locator("#full_name")).to_be_focused()
    page.fill("#phone", "12345")
    page.locator("#phone").blur()
    expect(page.locator("#phone-error")).to_contain_text("valid 10-digit Indian mobile")


def test_appointment_form_submits_successfully(page: Page, live_server):
    # Stand-in for WhatsApp so the test never leaves the machine.
    page.route(
        "https://wa.me/**",
        lambda route: route.fulfill(status=200, content_type="text/html", body="<title>WhatsApp stub</title>"),
    )
    page.goto(live_server + "/appointment", wait_until="networkidle")
    expect(page.locator("[data-whatsapp-hint]")).to_be_visible()
    page.fill("#full_name", "Lakshmi Narayanan")
    page.fill("#phone", "98400 12345")
    min_date = page.get_attribute("#preferred_date", "min")
    max_date = page.get_attribute("#preferred_date", "max")
    assert min_date and max_date
    page.fill("#preferred_date", max_date)
    page.locator(".session-option", has_text="Evening").click()
    page.select_option("#preferred_time", "17:30")
    page.fill("#message", "Right shoulder pain for two months.")
    page.locator("input[name=consent]").check()
    page.get_by_role("button", name="Send Appointment Request").click()

    # Once the request is saved, WhatsApp opens straight away in the same tab,
    # with the patient's details but not their free-text message.
    page.wait_for_url(re.compile(r"^https://wa\.me/"), timeout=8000)
    url = page.url
    assert url.startswith("https://wa.me/919445489809?text=")
    text = parse_qs(urlsplit(url).query)["text"][0]
    assert text.startswith("Hello SMAHIE ORTHO CARE, I have requested an appointment")
    for expected in (
        "Name: Lakshmi Narayanan",
        "Mobile: 98400 12345",
        "Session: Evening (05:00 PM",
        "Preferred time: 5:30 PM",
    ):
        assert expected in text
    assert "Preferred date: " in text and max_date[:4] in text
    assert "shoulder" not in text

    # Back from WhatsApp shows the confirmation, not an empty form.
    page.go_back()
    expect(page).to_have_url(live_server + "/appointment/received")
    expect(page.get_by_text("Request received").first).to_be_visible()
    expect(page.get_by_text("contact you to confirm the availability").first).to_be_visible()


@pytest.mark.parametrize(
    ("phone", "email"),
    [("98400 12345", "karthik@example.com"), ("", "karthik@example.com"), ("98400 12345", "")],
)
def test_contact_question_opens_whatsapp_after_submission(page: Page, live_server, phone, email):
    page.route(
        "https://wa.me/**",
        lambda route: route.fulfill(status=200, content_type="text/html", body="<title>WhatsApp stub</title>"),
    )
    page.goto(live_server + "/contact", wait_until="networkidle")
    expect(page.locator("[data-whatsapp-hint]")).to_be_visible()
    page.fill("#c-name", "Karthik Raman")
    page.fill("#c-phone", phone)
    page.fill("#c-email", email)
    message = "Do you have parking near the clinic?\nIs it near A & B? நன்றி."
    page.fill("#c-message", message)
    page.locator("input[name=consent]").check()
    with page.expect_response(lambda response: response.url.endswith("/api/contact")) as submitted:
        page.get_by_role("button", name="Send Message").click()
    assert submitted.value.ok

    page.wait_for_url(re.compile(r"^https://wa\.me/"), timeout=8000)
    url = urlsplit(page.url)
    assert url.path == "/919445489809"
    expected = [
        "Hello SMAHIE ORTHO CARE, I have just sent a general question on your website.",
        "",
        "Name: Karthik Raman",
    ]
    if phone:
        expected.append(f"Mobile Number: {phone}")
    if email:
        expected.append(f"Email: {email}")
    expected.append(f"Message: {message}")
    assert parse_qs(url.query)["text"] == ["\n".join(expected)]

    page.go_back()
    expect(page).to_have_url(live_server + "/contact?sent=1#contact-form")
    expect(page.get_by_role("heading", name="Message sent")).to_be_visible()
    expect(page.get_by_role("link", name="Send on WhatsApp")).to_be_visible()


def test_selecting_time_selects_its_session(page: Page, live_server):
    page.goto(live_server + "/appointment", wait_until="networkidle")
    page.select_option("#preferred_time", "11:00")
    expect(page.locator("input[name=preferred_session][value=morning]")).to_be_checked()


def test_anatomy_guide_tabs(page: Page, live_server):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(live_server + "/", wait_until="networkidle")
    tabs = page.get_by_role("tablist", name="Areas of the body")
    tabs.scroll_into_view_if_needed()
    knee = tabs.get_by_role("tab", name="Knee")
    knee.click()
    expect(knee).to_have_attribute("aria-selected", "true")
    panel = page.locator("#anat-panel-knee")
    expect(panel).to_be_visible()
    expect(panel).to_contain_text("climbing stairs")
    expect(page.locator('[data-anat-region="knee"]')).to_have_class(re.compile("is-active"))
    page.keyboard.press("ArrowRight")
    expect(tabs.get_by_role("tab", name="Ankle")).to_be_focused()
    expect(page.locator("#anat-panel-ankle")).to_be_visible()
    expect(panel).to_be_hidden()


def test_gallery_lightbox_keyboard(page: Page, live_server):
    page.goto(live_server + "/gallery", wait_until="networkidle")
    first = page.locator("[data-gallery-item]").first
    first.click()
    dialog = page.locator("#lightbox")
    expect(dialog).to_be_visible()
    counter = dialog.locator("[data-lightbox-counter]")
    expect(counter).to_have_text("1 / 5")
    page.keyboard.press("ArrowRight")
    expect(counter).to_have_text("2 / 5")
    page.keyboard.press("ArrowLeft")
    page.keyboard.press("ArrowLeft")
    expect(counter).to_have_text("5 / 5")
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(first).to_be_focused()


def test_faq_accordion(page: Page, live_server):
    page.goto(live_server + "/faq", wait_until="networkidle")
    question = page.get_by_role("button", name=re.compile("Is my appointment confirmed"))
    expect(question).to_have_attribute("aria-expanded", "false")
    question.click()
    expect(question).to_have_attribute("aria-expanded", "true")
    expect(page.get_by_text("Your appointment is confirmed only when")).to_be_visible()


def test_copy_phone_number(page: Page, live_server, context):
    context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.goto(live_server + "/contact", wait_until="networkidle")
    page.get_by_role("button", name="Copy number").first.click()
    expect(page.locator("[data-toast]")).to_contain_text("copied")


def test_back_to_top(page: Page, live_server):
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(live_server + "/faq", wait_until="networkidle")
    page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
    button = page.get_by_role("button", name="Back to top")
    expect(button).to_have_class(re.compile("is-visible"))
    button.click()
    for _ in range(50):
        if page.evaluate("window.scrollY") < 50:
            break
        page.wait_for_timeout(100)
    assert page.evaluate("window.scrollY") < 50


def test_reduced_motion_shows_all_content_immediately(browser, live_server):
    context = browser.new_context(reduced_motion="reduce", viewport={"width": 1280, "height": 800})
    page = context.new_page()
    page.goto(live_server + "/", wait_until="domcontentloaded")
    assert "motion-ok" not in page.evaluate("document.documentElement.className")
    expect(page.locator(".loader")).to_be_hidden()
    expect(page.locator("#hero-title")).to_be_visible()
    hidden = page.evaluate(
        """() => [...document.querySelectorAll('[data-anim], [data-anim-child], [data-hero], [data-story-item]')]
              .filter(e => getComputedStyle(e).opacity === '0' || getComputedStyle(e).visibility === 'hidden').length"""
    )
    assert hidden == 0
    assert page.evaluate("document.documentElement.classList.contains('lenis')") is False
    context.close()


def test_animated_content_is_revealed_after_scrolling(page: Page, live_server):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(live_server + "/", wait_until="networkidle")
    page.wait_for_timeout(2500)
    height = page.evaluate("document.documentElement.scrollHeight")
    for y in range(0, height, 500):
        page.evaluate(f"window.scrollTo(0, {y})")
        page.wait_for_timeout(60)
    page.wait_for_timeout(1500)
    hidden = page.evaluate(
        """() => [...document.querySelectorAll('[data-anim="up"], [data-anim="fade"], [data-anim-child]')]
              .filter(e => getComputedStyle(e).opacity === '0').map(e => e.className)"""
    )
    assert hidden == []


def test_works_without_javascript(browser, live_server):
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    page.goto(live_server + "/")
    expect(page.locator("#hero-title")).to_be_visible()
    expect(page.locator("#anat-panel-ankle")).to_be_visible()
    page.goto(live_server + "/faq")
    expect(page.get_by_text("Your appointment is confirmed only when")).to_be_visible()
    context.close()


def test_show_map_loads_google_map_on_request(page: Page, live_server, console_errors):
    requested: list[str] = []

    def stub(route):
        requested.append(route.request.url)
        route.fulfill(status=200, content_type="text/html", body="<title>Map stub</title>")

    page.route("https://www.google.com/**", stub)
    page.goto(live_server + "/contact", wait_until="networkidle")
    panel = page.locator("[data-map-panel]")
    expect(panel.locator(".location-panel__note")).to_be_visible()
    assert requested == []  # nothing is fetched from Google until asked

    panel.get_by_role("button", name="Show map").click()
    frame = panel.locator("iframe.location-panel__iframe")
    expect(frame).to_be_visible()
    expect(frame).to_have_attribute("title", re.compile(r"^Map showing SMAHIE ORTHO CARE, 4th Cross St"))
    expect(frame).to_be_focused()
    expect(panel.locator(".location-panel__card")).to_be_hidden()
    page.wait_for_timeout(300)
    assert len(requested) == 1
    assert requested[0].startswith("https://www.google.com/maps?q=SMAHIE+ORTHO+CARE")
    assert console_errors == []  # the CSP allows the frame


def test_map_panel_without_javascript_offers_directions(browser, live_server):
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    page.goto(live_server + "/contact")
    panel = page.locator("[data-map-panel]")
    expect(panel.get_by_role("button", name="Show map")).to_be_hidden()
    expect(panel.get_by_role("link", name=re.compile("Get directions"))).to_be_visible()
    context.close()


def test_reviews_scroll_inside_cards_and_arrows(page: Page, live_server, console_errors):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(live_server + "/", wait_until="networkidle")
    section = page.locator("section.reviews")
    section.scroll_into_view_if_needed()
    expect(section.locator(".reviews__summary")).to_contain_text("5-star reviews on Google")
    expect(section.get_by_role("img", name="Rated 5 out of 5")).to_have_count(6)

    cards = section.locator("[data-review]")
    heights = {round(box["height"]) for box in (cards.nth(i).bounding_box() for i in range(5))}
    assert len(heights) == 1  # every card is the same size
    assert section.get_by_role("button", name="Read more").count() == 0

    # The long first review scrolls inside its card, with the mouse wheel or the keyboard.
    text = cards.first.locator("[data-review-text]")
    assert text.evaluate("el => el.scrollHeight > el.clientHeight")
    expect(text).to_have_attribute("tabindex", "0")
    expect(text).to_have_class(re.compile("has-more"))
    text.hover()  # waits until the card has finished animating in
    page_y = page.evaluate("() => window.scrollY")
    page.mouse.wheel(0, 120)
    expect(text).to_have_class(re.compile("has-above"))
    assert text.evaluate("el => el.scrollTop") > 0
    assert page.evaluate("() => window.scrollY") == page_y  # the page itself did not move
    text.focus()
    page.keyboard.press("End")
    expect(text).not_to_have_class(re.compile("has-more"))  # reached the end of the review

    track = section.locator("[data-reviews-track]")
    prev = section.get_by_role("button", name="Previous reviews")
    nxt = section.get_by_role("button", name="Next reviews")
    expect(prev).to_have_attribute("aria-disabled", "true")
    nxt.click()
    expect(prev).to_have_attribute("aria-disabled", "false")  # the row has moved
    nxt.click()
    expect(nxt).to_have_attribute("aria-disabled", "true")  # end of the row
    assert track.evaluate("el => Math.abs(el.scrollLeft - (el.scrollWidth - el.clientWidth)) <= 1")
    assert console_errors == []


def test_reviews_without_javascript_show_in_full(browser, live_server):
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    page.goto(live_server + "/")
    section = page.locator("section.reviews")
    expect(section.get_by_text("extremely thankful for the care he provided")).to_be_visible()
    expect(section.get_by_text("She was very happy with his care.")).to_be_visible()  # fifth review, no scrolling
    expect(section.locator("[data-reviews-controls]")).to_be_hidden()
    context.close()
