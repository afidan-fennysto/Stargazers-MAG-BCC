"""The three screenshot-driven middleware decisions:
the flight-page upgrade pop-up, payment travel insurance, and the fare-freeze toggle."""

from datetime import timedelta

import pytest

from conftest import TODAY


def form(**overrides) -> dict:
    base = {
        "origin": "KUL", "destination": "SIN",
        "departure_date": (TODAY + timedelta(days=25)).isoformat(),
        "return_date": (TODAY + timedelta(days=26)).isoformat(),
        "adults": 1, "children": 0, "infants": 0, "fare": "value",
        "flight_id": None, "contact_email": "me@acme-demo.example",
        "enrich_number": "", "enrich_tier": None, "holds": [], "holds_insurance": False,
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------- flight pop-up
def test_popup_shows_once_for_a_value_fare(make_engine):
    r = make_engine().flight_popup(form(fare="value"), leg="departing", chosen_fare="value")
    assert r["show"] is True
    assert r["title"] == "Experience comfort" and r["upgrade_price_myr"] == 80.0
    assert r["image"]  # the webp banner


def test_popup_hidden_when_already_flex(make_engine):
    r = make_engine().flight_popup(form(fare="flex"), leg="departing", chosen_fare="flex")
    assert r["show"] is False and "pointless" in r["reason"]


def test_popup_hidden_when_already_business(make_engine):
    r = make_engine().flight_popup(form(fare="business"), leg="departing", chosen_fare="business")
    assert r["show"] is False


def test_popup_not_shown_twice_on_the_return_flight(make_engine):
    eng = make_engine()
    first = eng.flight_popup(form(), leg="departing", chosen_fare="value", seen_before=[])
    assert first["show"] is True
    again = eng.flight_popup(form(), leg="returning", chosen_fare="value", seen_before=["departing"])
    assert again["show"] is False and "repetitive" in again["reason"]


def test_popup_hidden_after_the_passenger_closed_it(make_engine):
    r = make_engine().flight_popup(form(), leg="departing", chosen_fare="value", dismissed=True)
    assert r["show"] is False and "closed" in r["reason"]


# ---------------------------------------------------------------- travel insurance
def test_insurance_shown_to_a_new_traveller(make_engine):
    r = make_engine().travel_insurance(form())
    assert r["show"] is True and r["per_passenger_per_day_myr"] == 16.5


def test_insurance_hidden_for_a_gold_member(make_engine):
    r = make_engine().travel_insurance(form(enrich_tier="gold"))
    assert r["show"] is False and "Frequent flyer" in r["reason"]


def test_insurance_hidden_for_a_platinum_member(make_engine):
    assert make_engine().travel_insurance(form(enrich_tier="platinum"))["show"] is False


def test_insurance_still_shown_to_a_club_member(make_engine):
    assert make_engine().travel_insurance(form(enrich_tier="club"))["show"] is True


def test_insurance_hidden_when_passenger_already_holds_cover(make_engine):
    r = make_engine().travel_insurance(form(), holds_insurance=True)
    assert r["show"] is False and "already" in r["reason"]


# ---------------------------------------------------------------- fare freeze
def test_fare_freeze_shown_when_booked_well_ahead(make_engine):
    r = make_engine().fare_freeze(form(
        departure_date=(TODAY + timedelta(days=30)).isoformat(),
        return_date=(TODAY + timedelta(days=37)).isoformat()))
    assert r["show"] is True and r["hold_hours"] == 72


def test_fare_freeze_hidden_for_a_last_minute_trip(make_engine):
    r = make_engine().fare_freeze(form(
        departure_date=(TODAY + timedelta(days=2)).isoformat(),
        return_date=(TODAY + timedelta(days=4)).isoformat()))
    assert r["show"] is False and "about to pay" in r["reason"]


# ---------------------------------------------------------------- via the API
@pytest.fixture
def client(tmp_path):
    from fastapi.testclient import TestClient
    from app.main import create_app
    return TestClient(create_app(events_path=tmp_path / "events.jsonl"))


def api_form(**overrides):
    from datetime import date
    base = form()
    base["departure_date"] = (date.today() + timedelta(days=25)).isoformat()
    base["return_date"] = (date.today() + timedelta(days=26)).isoformat()
    base.update(overrides)
    return base


def test_api_flight_popup(client):
    r = client.post("/flight-popup", json={"booking": api_form(), "leg": "departing", "chosen_fare": "value"})
    assert r.status_code == 200 and r.json()["show"] is True
    r2 = client.post("/flight-popup", json={"booking": api_form(fare="flex"), "chosen_fare": "flex"})
    assert r2.json()["show"] is False


def test_api_travel_insurance(client):
    assert client.post("/travel-insurance", json={"booking": api_form()}).json()["show"] is True
    gold = client.post("/travel-insurance", json={"booking": api_form(enrich_tier="gold")})
    assert gold.json()["show"] is False


def test_api_fare_freeze(client):
    assert client.post("/fare-freeze", json={"booking": api_form()}).json()["show"] is True
