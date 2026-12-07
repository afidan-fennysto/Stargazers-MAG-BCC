"""Browser test of the booking demo. Drives Microsoft Edge through every page.

Not part of the normal test run (it needs a browser). Run it with e2e.cmd.
It also saves screenshots to app-demo/out/screenshots/ for the report.
"""

import re
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

PROTOTYPE = Path(__file__).resolve().parent.parent
SHOTS = PROTOTYPE / "out" / "screenshots"

# Words a visitor must never see (plain-language rule).
BANNED = [r"\bS[1-5]\b", r"T-72h", r"T-24h", r"T-14d", r"pre_landing", r"\bPNR\b", r"\bhero\b",
          r"\bdrawer\b", r"\bTreatment\b", r"\bControl\b", r"stock gate", r"\bsuppressed\b", r"\bquiet\b"]


@pytest.fixture(scope="session")
def base():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
                            cwd=PROTOTYPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(60):
        try:
            urllib.request.urlopen(url + "/stages", timeout=1)
            break
        except Exception:
            time.sleep(0.25)
    else:
        proc.kill()
        raise RuntimeError("server did not start")
    yield url
    proc.kill()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        yield b
        b.close()


@pytest.fixture
def page(browser):
    ctx = browser.new_context(viewport={"width": 1366, "height": 900})
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.js_errors = errors
    yield pg
    ctx.close()
    ignorable = ("favicon", "404")
    real = [e for e in errors if not any(w in e.lower() for w in ignorable)]
    assert not real, f"browser reported errors: {real}"


def shot(page, folder, name):
    page.add_style_tag(content=".demo-panel{position:static!important;max-height:none!important}"
                               " body,body.panel-open{padding-bottom:0!important}")
    d = SHOTS / folder
    d.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(d / f"{name}.png"), full_page=True)


def assert_plain(page):
    text = page.inner_text("body")
    for pattern in BANNED:
        assert not re.search(pattern, text), f"jargon '{pattern}' visible on {page.url}"


def panel_text(page):
    return page.inner_text(".demo-panel")


def pick_preset(page, base, preset_id):
    page.goto(base + "/ui/booking/search.html")
    page.click(f'button[data-preset="{preset_id}"]')


def choose_flight_fare(page, fare="value", folder=None, name="flights"):
    """On a flight page: open Economy, pick a fare, screenshot, press Done/Confirm."""
    page.wait_for_selector(".flight")
    page.wait_for_selector(".fare-panel")
    page.click(f'.fare-card[data-fare="{fare}"]')
    if folder:
        shot(page, folder, name)
    page.click(".summary .btn.block")


def handle_popup(page, upgrade=False):
    """If the upgrade pop-up is open, close it; otherwise do nothing."""
    try:
        page.wait_for_selector(".popup", timeout=1500)
    except Exception:
        return False
    page.click(".popup .btn-light" if upgrade else ".popup .linkbtn-light")
    return True


def to_passengers(page, base, preset_id, fare="value", folder=None, upgrade_dep=False):
    """search -> departing -> (pop-up) -> returning -> (no pop-up) -> passengers."""
    pick_preset(page, base, preset_id)
    if folder:
        shot(page, folder, "01-search")
    page.click("button[type=submit]")
    # departing flight
    page.wait_for_url("**/departing.html")
    choose_flight_fare(page, fare, folder, "02-departing")
    popped = handle_popup(page, upgrade=upgrade_dep)
    # returning flight (only on a return trip)
    try:
        page.wait_for_url("**/returning.html", timeout=2000)
        on_return = True
    except Exception:
        on_return = False
    if on_return:
        choose_flight_fare(page, fare, folder, "03-returning")
        # the pop-up must NOT appear again on the return leg
        reappeared = handle_popup(page)
        assert not reappeared, "the upgrade pop-up should not reappear on the returning flight"
    page.wait_for_url("**/passengers.html")
    return popped, on_return


def pass_passengers(page, folder=None):
    page.wait_for_selector("#continueBtn")
    page.wait_for_selector(".demo-panel .ok")
    if folder:
        shot(page, folder, "04-passengers")
    page.click("#continueBtn")  # go to extra services


def rec_titles(page):
    return [t.strip() for t in page.locator(".addon.rec h3").all_inner_texts()]


def run_to_extras(page, base, preset_id, fare="value", folder=None):
    to_passengers(page, base, preset_id, fare, folder)
    pass_passengers(page, folder)
    page.wait_for_selector(".addon", state="attached")
    return page


def switch_to_smart(page):
    """The extra-services page now opens on the current checkout by default.
    Click the 'With MH SmartOffer' tab to see the recommendations."""
    page.click('button[data-mode="smart"]')
    page.wait_for_selector('button[data-mode="smart"].on')


# ---------------------------------------------------------------- search page
def test_demo_traveller_fills_every_textbox(page, base):
    pick_preset(page, base, "corporate_day_trip")
    assert page.input_value("#from") == "KUL" and page.input_value("#to") == "SIN"
    assert page.input_value("#depart") and page.input_value("#return")
    assert page.input_value("#adults") == "1" and page.input_value("#children") == "0"


def test_search_page_has_no_destination_image_strip(page, base):
    # The webp images belong on the extra-services cards, not the search page.
    page.goto(base + "/ui/booking/search.html")
    page.wait_for_selector("form")
    assert page.locator(".dest-strip").count() == 0
    shot(page, "pages", "search")


def test_form_can_be_filled_by_hand_and_validates(page, base):
    page.goto(base + "/ui/booking/search.html")
    page.click("button[type=submit]")
    text = page.inner_text(".errors")
    assert "Choose where you are flying from." in text
    assert_plain(page)


# ---------------------------------------------------------------- flight pages + pop-up
def test_departing_and_returning_are_separate_pages_with_all_options(page, base):
    pick_preset(page, base, "corporate_day_trip")  # KUL-SIN return, 2 flights each way
    page.click("button[type=submit]")
    page.wait_for_url("**/departing.html")
    assert "Departing flight" in page.inner_text("h1")
    assert page.locator(".flight").count() >= 1   # all departing options listed
    choose_flight_fare(page, "value")
    handle_popup(page)  # dismiss the pop-up if shown
    page.wait_for_url("**/returning.html")
    assert "Returning flight" in page.inner_text("h1")
    assert "Departing flight:" in page.inner_text(".card.flat")  # the chosen outbound is shown


def test_upgrade_popup_shows_once_then_is_suppressed_on_return(page, base):
    pick_preset(page, base, "corporate_day_trip")
    page.click("button[type=submit]")
    page.wait_for_url("**/departing.html")
    choose_flight_fare(page, "value", "pages", "popup-before")
    page.wait_for_selector(".popup")
    shot(page, "pages", "upgrade-popup")
    assert "Experience comfort" in page.inner_text(".popup")
    page.click(".popup .linkbtn-light")  # continue without upgrading
    page.wait_for_url("**/returning.html")
    choose_flight_fare(page, "value")
    # must not reappear
    reappeared = handle_popup(page)
    assert reappeared is False
    page.wait_for_url("**/passengers.html")


def test_no_popup_when_flex_is_chosen(page, base):
    pick_preset(page, base, "corporate_day_trip")
    page.click("button[type=submit]")
    page.wait_for_url("**/departing.html")
    choose_flight_fare(page, "flex")
    assert handle_popup(page) is False  # pointless, so suppressed
    page.wait_for_url("**/returning.html")


def test_oneway_skips_the_returning_page(page, base):
    pick_preset(page, base, "klia_transit")  # one-way
    page.click("button[type=submit]")
    page.wait_for_url("**/departing.html")
    choose_flight_fare(page, "value")
    handle_popup(page)
    page.wait_for_url("**/passengers.html")  # straight to passengers, no return leg


# ---------------------------------------------------------------- passenger side panel + Enrich
def test_passenger_form_opens_in_a_side_panel(page, base):
    to_passengers(page, base, "weekend_shopper")
    page.click('.pax-card[data-slot="0"] button')
    page.wait_for_selector(".side-panel")
    assert "Adult 1" in page.inner_text(".side-panel")
    shot(page, "pages", "passenger-side-panel")
    page.click(".side-panel .close")
    expect(page.locator(".side-panel")).to_have_count(0)


def test_enrich_signup_prompt_hidden_for_members(page, base):
    # corporate_day_trip has an Enrich number -> no sign-up prompt
    to_passengers(page, base, "corporate_day_trip")
    assert page.locator("#enrichSignup").count() == 0
    assert "Enrich member recognised" in page.inner_text(".card")
    # weekend_shopper also has an Enrich number; use klia_transit (no FF number) to see the prompt
    to_passengers(page, base, "klia_transit")
    assert page.locator("#enrichSignup").count() == 1
    assert_plain(page)


def test_other_airline_frequent_flyer_option_exists(page, base):
    to_passengers(page, base, "klia_transit")
    page.click('.pax-card[data-slot="0"] button')
    page.wait_for_selector(".side-panel")
    options = page.locator(".side-panel select").nth(1).inner_text()
    assert "Another airline" in options


# ---------------------------------------------------------------- extra services: images + fare freeze
def test_extra_services_cards_have_images(page, base):
    run_to_extras(page, base, "family_longhaul", folder="family")
    page.wait_for_selector(".addon-img")
    assert page.locator(".addon-img").count() >= 3
    shot(page, "family", "05-extras")


def test_fare_freeze_shown_for_a_far_ahead_booking(page, base):
    run_to_extras(page, base, "family_longhaul")  # booked 120 days ahead
    switch_to_smart(page)                          # Fare Freeze is an MH SmartOffer decision
    page.wait_for_selector(".fare-freeze")
    assert "Fare Freeze" in page.inner_text(".fare-freeze")
    # the demo panel explains the Fare Freeze decision (headings are CSS-uppercased, so match loosely)
    page.wait_for_function("() => /fare freeze/i.test(document.querySelector('.demo-panel').innerText)")
    # toggle it on (the raw checkbox is styled-hidden, so click the visible track) and see it in the sidebar
    page.click(".fare-freeze .toggle .track")
    page.wait_for_function("() => document.querySelector('.summary').innerText.includes('Fare Freeze')")


def test_current_checkout_has_no_fare_freeze_or_recommendations(page, base):
    # The page opens on the current checkout by default: no recommendations, no fare freeze.
    run_to_extras(page, base, "corporate_day_trip")
    assert page.locator('button[data-mode="current"].on').count() == 1  # current is the default tab
    assert page.locator(".addon.rec").count() == 0
    assert page.locator("#fareFreeze").count() == 0
    # switching to MH SmartOffer brings the recommendations in
    switch_to_smart(page)
    page.wait_for_selector(".addon.rec")
    assert page.locator(".addon.rec").count() >= 1


# ---------------------------------------------------------------- payment: travel insurance
def test_insurance_shown_to_a_new_traveller(page, base):
    run_to_extras(page, base, "weekend_shopper")   # club member -> insurance shown
    page.click("#toReview")
    page.wait_for_selector('.insurance[data-insurance="show"]')
    assert "Travel insurance" in page.inner_text(".insurance")
    assert page.locator(".ins-choice").count() == 3
    shot(page, "pages", "payment-insurance-shown")
    assert_plain(page)


def test_insurance_hidden_for_a_gold_member(page, base):
    run_to_extras(page, base, "enrich_gold")       # gold member -> insurance hidden
    page.click("#toReview")
    page.wait_for_selector('.insurance[data-insurance="hide"]')
    assert "did not add a travel insurance step" in page.inner_text(".insurance")
    assert "Frequent flyer" in panel_text(page)
    shot(page, "pages", "payment-insurance-hidden")


def test_selecting_insurance_adds_it_to_the_total(page, base):
    run_to_extras(page, base, "weekend_shopper")
    page.click("#toReview")
    page.wait_for_selector(".ins-choice")
    page.click('.ins-choice[data-choice="per_trip"]')
    assert "Travel insurance" in page.inner_text(".summary")


# ---------------------------------------------------------------- full journey + confirmation
def test_full_booking_through_to_after_trip(page, base):
    run_to_extras(page, base, "bundle_buyer", folder="bundle")
    # add the legroom + 15kg bundle
    page.wait_for_selector('.addon[data-offer="legroom_15kg"] .plus')
    page.click('.addon[data-offer="legroom_15kg"] .plus')
    page.click("#toReview")
    page.wait_for_selector("#payBtn")
    shot(page, "bundle", "06-review")
    page.click("#payBtn")
    expect(page.locator("#confirmation .ref")).to_have_text(re.compile(r"^DM[A-Z2-9]{4}$"))
    page.click("#toJourney")
    page.wait_for_selector('.moment[data-stage="T-72h"]')
    three_days = page.inner_text('.moment[data-stage="T-72h"]')
    assert "MHupgrade" in three_days and "Enrich Points" in three_days
    shot(page, "bundle", "07-after-booking")
    assert_plain(page)


# ---------------------------------------------------------------- landing + compare
def test_flight_popup_never_errors_mid_flow(page, base):
    # Regression: the departing -> returning -> passengers flow must not 422 on /flight-popup,
    # even before the contact email is entered (it is filled on the passenger page).
    errors = []
    page.on("response", lambda r: errors.append((r.url, r.status)) if (
        r.request.method == "POST" and "/flight-popup" in r.url and r.status >= 400) else None)
    # a) preset (has an email in storage)
    to_passengers(page, base, "corporate_day_trip")
    # b) hand-filled, no email at the flight step
    page.goto(base + "/ui/booking/search.html")
    from datetime import timedelta
    d = date.today() + timedelta(days=40)
    while d.weekday() > 3:
        d += timedelta(days=1)
    page.select_option("#from", "KUL")
    page.select_option("#to", "NRT")
    page.fill("#depart", d.isoformat())
    page.fill("#return", (d + timedelta(days=7)).isoformat())
    page.click("button[type=submit]")
    page.wait_for_url("**/departing.html")
    choose_flight_fare(page, "value")
    handle_popup(page)
    page.wait_for_url("**/returning.html")
    choose_flight_fare(page, "value")
    handle_popup(page)
    page.wait_for_url("**/passengers.html")
    assert not errors, f"/flight-popup returned errors: {errors}"


# ---------------------------------------------------------------- meeting features
def test_business_opens_into_two_subfares(page, base):
    # M8 (illustrative): Business now opens into Business Saver and Business Flex,
    # the same way Economy opens into Value, Basic and Flex.
    pick_preset(page, base, "corporate_day_trip")
    page.click("button[type=submit]")
    page.wait_for_url("**/departing.html")
    page.wait_for_selector(".flight")
    page.click(".flight .fare-box:has-text('Business')")
    page.wait_for_selector('.fare-card[data-fare="business_saver"]')
    assert page.locator('.fare-card[data-fare="business_flex"]').count() == 1
    text = page.inner_text(".fare-panel")
    assert "Business Saver" in text and "Business Flex" in text
    shot(page, "pages", "business-subfares")
    assert_plain(page)


def test_weekend_shopper_sees_a_soft_option_not_a_blank_page(page, base):
    # M5/M10: the booking stage is deliberately quiet for a weekend shopper, but
    # the web demo shows one gentle "available, not a priority" option so it does
    # not look broken.
    run_to_extras(page, base, "weekend_shopper")
    switch_to_smart(page)
    page.wait_for_selector(".addon.rec")
    assert "not a priority" in page.inner_text(".addon.rec").lower()
    # the demo panel lists the passenger's feature tags
    assert "described by" in panel_text(page).lower()
    assert_plain(page)


def test_landing_page_and_compare_use_plain_words(page, base):
    page.goto(base + "/")
    assert "Illustrative, mock data" in page.inner_text("body")
    page.goto(base + "/ui/compare.html")
    page.wait_for_selector(".card")
    assert "With MH SmartOffer" in page.inner_text("body")
    assert_plain(page)


def test_extra_services_have_no_price_to_be_confirmed(page, base):
    # 2nd mentor review: logical mock prices replace "price to be confirmed".
    # Current checkout (the default) lists every static card.
    run_to_extras(page, base, "corporate_day_trip")
    page.wait_for_selector(".addon-grid .addon")
    assert "to be confirmed" not in page.inner_text("#app").lower()
    # In MH SmartOffer mode, open the full list too, so every recommended card
    # and every drawer card is on the page, and confirm none says "to be confirmed".
    switch_to_smart(page)
    page.wait_for_selector(".addon.rec")
    page.click("#viewAll")
    page.wait_for_selector("#allAddons .addon")
    assert "to be confirmed" not in page.inner_text("#app").lower()
    # the preferred seat shows a 'from' price (it varies by seat position)
    seat = page.inner_text('.addon[data-offer="preferred_seat"]')
    assert "MYR" in seat and "to be confirmed" not in seat.lower()


def test_view_all_addons_is_a_separate_button_in_smart_mode(page, base):
    # The "View all add-ons" control is its own button under the price summary,
    # separate from the recommendations, shown in MH SmartOffer mode.
    run_to_extras(page, base, "corporate_day_trip")
    switch_to_smart(page)
    page.wait_for_selector(".addon.rec")
    assert page.locator("#allAddons").count() == 0      # full list hidden at first
    page.click("#viewAll")
    page.wait_for_selector("#allAddons .addon")         # opens the full list
    assert page.locator("#allAddons").count() == 1
    page.click("#viewAll")                              # and closes it again
    page.wait_for_function("() => !document.querySelector('#allAddons')")


def test_journey_channels_are_collapsible_dropdowns(page, base):
    # 2nd mentor review: each channel (website / email / mobile) is a drop-down.
    run_to_extras(page, base, "bundle_buyer")
    page.click("#toReview")
    page.wait_for_selector("#payBtn")
    page.click("#payBtn")
    page.wait_for_selector("#confirmation .ref")
    page.click("#toJourney")
    page.wait_for_selector(".moment")
    first = page.locator(".moment").first
    # three channel drop-downs per moment; the website one is open by default
    assert first.locator("details.chan-drop").count() == 3
    assert first.locator("details.chan-drop[open]").count() == 1
    # the email drop-down opens when its summary is clicked
    email = first.locator("details.chan-drop", has_text="By email")
    assert email.evaluate("d => d.open") is False
    email.locator("summary").click()
    assert email.evaluate("d => d.open") is True
    assert_plain(page)
