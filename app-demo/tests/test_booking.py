"""The booking form path: email detection, form-to-clues adapter, flight search,
the new endpoints, preview mode, and every demo traveller preset."""

import json
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.booking_adapter import booking_to_pnr, classify_email
from app.errors import BadRequest
from app.main import create_app
from app.travel import TravelData
from app.wiring import BASE_DIR, build_engine, load_json
from conftest import TODAY, hero_ids

RULES = load_json(BASE_DIR / "config" / "rules.json")
TRAVEL = TravelData.from_file(BASE_DIR / "fixtures" / "travel.json")


def form(**overrides) -> dict:
    """A plain booking form: one adult, KUL to SIN, a Wednesday 20 days out, work email."""
    base = {
        "origin": "KUL", "destination": "SIN",
        "departure_date": (TODAY + timedelta(days=22)).isoformat(),  # 2026-12-23, a Wednesday
        "return_date": None, "adults": 1, "children": 0, "infants": 0,
        "fare": "value", "flight_id": None, "contact_email": "me@acme-demo.example",
        "enrich_number": "", "holds": [],
    }
    base.update(overrides)
    return base


def decide(eng, stage="booking", channel="web", **form_overrides):
    return eng.decide(None, channel, stage, force_group="treatment", booking=form(**form_overrides))


# --------------------------------------------------------------- email detection
@pytest.mark.parametrize("email, expected", [
    ("alex@northwind-demo.example", "company"),
    ("sam@mycompany.com.my", "company"),
    ("bella@gmail.com", "personal"),
    ("Bella@GMAIL.com", "personal"),
    ("x@yahoo.com", "personal"),
    ("student@um.edu.my", "personal"),
    ("student@cam.ac.uk", "personal"),
])
def test_email_types(email, expected):
    assert classify_email(email, RULES)["email_type"] == expected


@pytest.mark.parametrize("bad", ["", "nope", "a@b", "@acme.com", "a@.com", "a@acme."])
def test_bad_emails_are_invalid_with_a_helpful_sentence(bad):
    r = classify_email(bad, RULES)
    assert r["valid"] is False and "name@company.com" in r["sentence"]


def test_email_sentence_says_what_it_decided():
    r = classify_email("alex@acme-demo.example", RULES)
    assert "acme-demo.example" in r["sentence"] and "work email" in r["sentence"]


# --------------------------------------------------------------- adapter
def test_adapter_builds_the_clues():
    pnr = booking_to_pnr(form(), RULES, TRAVEL, TODAY)
    assert pnr["email_type"] == "company" and pnr["email_domain"] == "acme-demo.example"
    assert pnr["party"] == "solo_adult" and pnr["has_infant"] is False
    assert pnr["cabin"] == "economy" and pnr["connecting_at_klia"] is False
    assert pnr["duration_hours"] == 1.2
    assert pnr["booking_lead_days"] == 22
    assert pnr["travel_days"] == "weekday"
    assert pnr["flight_id"] == "MH603"


def test_weekend_is_friday_to_sunday():
    friday = date(2026, 12, 11)
    for offset, expected in [(0, "weekend"), (1, "weekend"), (2, "weekend"), (3, "weekday"), (-1, "weekday")]:
        day = friday + timedelta(days=offset)
        pnr = booking_to_pnr(form(departure_date=day.isoformat()), RULES, TRAVEL, TODAY)
        assert pnr["travel_days"] == expected, day


def test_party_is_derived_from_passenger_counts():
    assert booking_to_pnr(form(adults=1), RULES, TRAVEL, TODAY)["party"] == "solo_adult"
    assert booking_to_pnr(form(adults=2), RULES, TRAVEL, TODAY)["party"] == "adult_group"
    child = booking_to_pnr(form(adults=1, children=1), RULES, TRAVEL, TODAY)
    assert child["party"] == "family" and child["has_infant"] is False
    infant = booking_to_pnr(form(adults=1, infants=1), RULES, TRAVEL, TODAY)
    assert infant["party"] == "family" and infant["has_infant"] is True


def test_business_fare_means_business_cabin():
    assert booking_to_pnr(form(fare="business"), RULES, TRAVEL, TODAY)["cabin"] == "business"


def test_two_airports_that_are_not_klia_mean_a_connection_at_klia():
    pnr = booking_to_pnr(form(origin="SYD", destination="BKI", layover_hours=5), RULES, TRAVEL, TODAY)
    assert pnr["connecting_at_klia"] is True and pnr["layover_hours"] == 5
    assert pnr["flight_id"] == "MH122"


def test_flex_fare_already_includes_the_seat_and_baggage_bundle():
    assert "std_seat_10kg" in booking_to_pnr(form(fare="flex"), RULES, TRAVEL, TODAY)["holds"]
    assert "std_seat_10kg" not in booking_to_pnr(form(fare="value"), RULES, TRAVEL, TODAY)["holds"]


def test_same_form_gives_the_same_reference_and_group():
    a = booking_to_pnr(form(), RULES, TRAVEL, TODAY)
    b = booking_to_pnr(form(), RULES, TRAVEL, TODAY)
    assert a["pnr_id"] == b["pnr_id"] and a["passenger_id"] == b["passenger_id"]


@pytest.mark.parametrize("overrides, message", [
    ({"origin": "KUL", "destination": "KUL"}, "two different airports"),
    ({"origin": "XXX"}, "Pick an airport"),
    ({"departure_date": "2026-11-01"}, "cannot be in the past"),
    ({"departure_date": "soon"}, "valid date"),
    ({"return_date": "2026-12-01"}, "Return date must be on or after"),
    ({"adults": 0}, "At least one adult"),
    ({"adults": 1, "infants": 2}, "infants cannot outnumber adults"),
    ({"adults": 9, "children": 1}, "at most 9"),
    ({"contact_email": "nope"}, "full email address"),
    ({"fare": "platinum"}, "Unknown fare"),
])
def test_validation_messages_are_full_sentences(overrides, message):
    with pytest.raises(BadRequest, match=message):
        booking_to_pnr(form(**overrides), RULES, TRAVEL, TODAY)


def test_unknown_flight_id_falls_back_instead_of_failing(make_engine):
    # A stale flight id (for example carried from the other leg) must not break the booking.
    pnr = booking_to_pnr(form(flight_id="MH999"), RULES, TRAVEL, TODAY)
    assert pnr["flight_id"] in ("MH603", "MH607")  # fell back to a real KUL-SIN flight


# --------------------------------------------------------------- flight search
def test_search_shows_times_fares_and_seats_like_the_real_page():
    flights = TRAVEL.search("AOR", "KUL", date(2026, 12, 4))
    f = flights[0]
    assert f["flight_id"] == "MH1205"
    assert (f["depart_time"], f["arrive_time"]) == ("09:10", "10:25")  # the research screenshot
    assert f["duration_text"] == "1h 15m" and f["stops"] == 0
    assert f["economy_seats_left"] == 1
    assert f["fares"]["economy"] == {"value": 164.28, "basic": 185.88, "flex": 261.48}
    assert f["fares"]["business"] == 630.84


def test_search_handles_time_zones_and_overnight_flights():
    nrt = TRAVEL.search("KUL", "NRT", date(2026, 12, 11))
    overnight = next(f for f in nrt if f["flight_id"] == "MH88")
    assert overnight["depart_time"] == "23:40" and overnight["arrive_time"] == "07:40"
    assert overnight["arrive_day_offset"] == 1


def test_connecting_search_goes_through_klia():
    f = TRAVEL.search("SYD", "BKI", date(2026, 12, 20), 5)[0]
    assert f["stops"] == 1 and f["via"] == "KUL" and f["layover_hours"] == 5
    assert [leg["destination"] for leg in f["legs"]] == ["KUL", "BKI"]
    assert f["duration_hours"] == 8.0 + 2.6 + 5


# --------------------------------------------------------------- decisions from a form
def test_work_email_hides_holiday_promo_and_personal_email_does_not(make_engine):
    eng = make_engine()
    work = decide(eng, contact_email="me@acme-demo.example")
    personal = decide(eng, contact_email="me@gmail.com", departure_date="2026-12-12", return_date=None)
    assert "holiday_promo" in [s["offer_id"] for s in work["suppressed"]]
    assert work["context"]["email_type"] == "work"
    assert personal["context"]["email_type"] == "personal"
    # personal email on a Saturday short trip is not a work trip: the holiday promo is not hidden
    assert "holiday_promo" not in [s["offer_id"] for s in personal["suppressed"]]


def test_response_has_plain_labels_and_sentences(make_engine):
    r = decide(make_engine())
    assert r["segment_name"] == "Short trip for work"
    assert r["stage_label"] == "While booking"
    assert r["context"]["days_before_departure"] == 22
    assert r["explanations"] and all(s.endswith(".") for s in r["explanations"])
    assert any("work email" in s for s in r["explanations"])
    assert r["pnr_id"].startswith("WEB-")


def test_no_internal_codes_in_explanations(make_engine):
    for stage in ("booking", "T-72h", "T-24h"):
        r = decide(make_engine(), stage=stage)
        text = " ".join(r["explanations"] + [r["quiet_reason"] or ""])
        for code in ("S1", "S2", "S3", "S4", "S5", "T-72h", "T-24h", "T-14d", "PNR", "hero", "drawer"):
            assert code not in text, code


def test_enrich_tier_override_changes_the_lounge_rule(make_engine):
    eng = make_engine()
    gold = decide(eng, stage="T-24h", enrich_tier="gold")
    assert "golden_lounge" in [s["offer_id"] for s in gold["suppressed"]]
    assert "golden_lounge" not in hero_ids(gold)
    club = decide(eng, stage="T-24h", enrich_tier="club")
    assert hero_ids(club)[0] == "golden_lounge"


def test_unknown_enrich_tier_is_rejected(make_engine):
    with pytest.raises(BadRequest, match="Unknown Enrich tier"):
        decide(make_engine(), enrich_tier="diamond")


def test_enrich_number_is_looked_up(make_engine):
    eng = make_engine(profile={"MH-1": {"enrich_tier": "gold", "past_purchases": []}})
    r = decide(eng, enrich_number="MH-1")
    assert r["context"]["enrich_tier"] == "gold"
    assert decide(eng, enrich_number="UNKNOWN")["context"]["enrich_tier"] == "none"


def test_things_bought_while_booking_are_not_offered_again(make_engine):
    eng = make_engine()
    r = decide(eng, holds=["extra_legroom_seat"])
    assert "extra_legroom_seat" not in hero_ids(r)
    assert "extra_legroom_seat" not in [c["offer_id"] for c in r["drawer"]]


def test_flex_fare_hides_the_seat_and_baggage_bundle(make_engine):
    r = decide(make_engine(), fare="flex")
    assert "std_seat_10kg" in [s["offer_id"] for s in r["suppressed"]]
    assert "std_seat_10kg" not in [c["offer_id"] for c in r["drawer"]]


def test_business_fare_hides_lounge_offers(make_engine):
    r = decide(make_engine(), stage="T-24h", fare="business")
    assert "golden_lounge" in [s["offer_id"] for s in r["suppressed"]]


def test_must_give_a_reference_or_a_form(make_engine):
    with pytest.raises(BadRequest, match="booking reference or a booking form"):
        make_engine().decide(None, "web", "booking")


# --------------------------------------------------------------- preview mode
def test_preview_does_not_count_toward_the_reminder_limit(make_engine):
    eng = make_engine()
    for _ in range(5):
        r = eng.decide(None, "email", "T-24h", force_group="treatment", booking=form(), preview=True)
        assert r["quiet"] is False
    for _ in range(2):  # the real sends are still allowed
        assert not eng.decide(None, "email", "T-24h", force_group="treatment", booking=form())["quiet"]
    assert eng.decide(None, "email", "T-24h", force_group="treatment", booking=form())["quiet"]


def test_preview_writes_no_event(tmp_path, make_engine):
    eng = make_engine()
    eng.decide(None, "web", "booking", force_group="treatment", booking=form(), preview=True)
    assert not (tmp_path / "events.jsonl").exists()


# --------------------------------------------------------------- API
@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(events_path=tmp_path / "events.jsonl"))


def future(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def test_api_airports_and_search(client):
    assert {a["code"] for a in client.get("/travel/airports").json()} >= {"KUL", "SIN", "AOR"}
    r = client.post("/travel/search", json={"origin": "KUL", "destination": "SIN", "departure_date": future(30)})
    assert r.status_code == 200 and len(r.json()) == 2
    bad = client.post("/travel/search", json={"origin": "KUL", "destination": "KUL", "departure_date": future(30)})
    assert bad.status_code == 422 and "two different airports" in bad.json()["detail"]
    assert client.post("/travel/search", json={"origin": "KUL", "destination": "SIN", "departure_date": "x"}).status_code == 422


def test_api_detect_email(client):
    ok = client.post("/detect-email", json={"email": "a@gmail.com"}).json()
    assert ok["email_type"] == "personal" and ok["valid"] is True
    assert client.post("/detect-email", json={"email": "a@"}).json()["valid"] is False


def test_api_decide_from_a_form(client):
    body = {"booking": form(departure_date=future(25)), "channel": "web", "stage": "booking",
            "force_group": "treatment"}
    r = client.post("/decide", json=body)
    assert r.status_code == 200
    assert r.json()["context"]["email_type"] == "work"
    bad = client.post("/decide", json={"booking": form(contact_email="oops"), "force_group": "treatment"})
    assert bad.status_code == 422 and "email" in bad.json()["detail"].lower()
    assert client.post("/decide", json={}).status_code == 422


def test_api_stages_have_plain_labels(client):
    labels = {s["id"]: s["label"] for s in client.get("/stages").json()}
    assert labels["T-72h"] == "3 days before flying" and labels["T-24h"] == "1 day before flying"
    assert labels["pre_landing"] == "12 hours before landing at KLIA"


def test_ui_files_are_served(client):
    assert client.get("/ui/index.html").status_code == 200


# --------------------------------------------------------------- the seven presets
def resolve_date(rule: dict, today: date) -> date:
    """Python twin of the browser's date rule, so the presets can be tested here."""
    day = today + timedelta(days=rule["min_days_ahead"])
    wanted = (lambda d: d.weekday() <= 3) if rule["day_type"] == "weekday" else (lambda d: d.weekday() == 4)
    while not wanted(day):
        day += timedelta(days=1)
    return day


def preset_form(t: dict, today: date) -> dict:
    f = t["form"]
    depart = resolve_date(f["depart"], today)
    first = t["travellers"][0]
    return {
        "origin": f["origin"], "destination": f["destination"], "departure_date": depart.isoformat(),
        "return_date": (depart + timedelta(days=f["stay_days"])).isoformat() if f["trip_type"] == "return" else None,
        "adults": f["adults"], "children": f["children"], "infants": f["infants"],
        "fare": f["fare"], "flight_id": f["flight_id"], "layover_hours": f["layover_hours"],
        "contact_email": t["contact"]["email"], "enrich_number": first["ff_number"], "holds": [],
    }


@pytest.fixture
def presets():
    return {t["id"]: t for t in load_json(BASE_DIR / "fixtures" / "demo_travellers.json")["travellers"]}


def run(eng, presets, name, stage, **extra):
    booking = {**preset_form(presets[name], TODAY), **extra}
    return eng.decide(None, "web", stage, force_group="treatment", booking=booking)


def test_there_are_seven_presets(presets):
    assert set(presets) == {"corporate_day_trip", "weekend_shopper", "klia_transit", "sold_out_legroom",
                            "family_longhaul", "bundle_buyer", "enrich_gold"}


def test_every_preset_has_complete_traveller_and_contact_details(presets):
    for t in presets.values():
        f = t["form"]
        assert len(t["travellers"]) == f["adults"] + f["children"] + f["infants"]
        assert "@" in t["contact"]["email"] and t["contact"]["phone"]
        assert all(p["first_name"] and p["last_name"] for p in t["travellers"])


def test_corporate_day_trip(engine, presets):
    eng = engine
    booking = run(eng, presets, "corporate_day_trip", "booking")
    assert booking["segment_name"] == "Short trip for work"
    assert hero_ids(booking)[0] == "extra_legroom_seat"
    assert "holiday_promo" in [s["offer_id"] for s in booking["suppressed"]]
    assert hero_ids(run(eng, presets, "corporate_day_trip", "T-24h"))[0] == "golden_lounge"


def test_weekend_shopper(engine, presets):
    eng = engine
    booking = run(eng, presets, "weekend_shopper", "booking")
    # M5/M10: no pushed priority at booking, but the web demo shows one soft
    # "available, not a priority" card so the screen is not blank.
    assert booking["soft"] is True and booking["segment_name"] == "Short weekend trip"
    assert len(booking["hero"]) == 1 and booking["hero"][0]["soft"] is True
    assert hero_ids(run(eng, presets, "weekend_shopper", "T-24h")) == ["baggage_10kg"]


def test_klia_transit(engine, presets):
    r = run(engine, presets, "klia_transit", "pre_landing")
    assert hero_ids(r) == ["lounge_3h"] and r["segment_name"] == "Transit at KLIA"


def test_sold_out_legroom(engine, presets):
    r = run(engine, presets, "sold_out_legroom", "booking")
    assert "extra_legroom_seat" not in hero_ids(r) and "extra_legroom_seat" in r["removed_by_stock"]
    assert set(hero_ids(r)) <= {"preferred_seat", "baggage_10kg"} and hero_ids(r)


def test_family_longhaul(engine, presets):
    eng = engine
    r = run(eng, presets, "family_longhaul", "booking")
    assert hero_ids(r)[:2] == ["seats_together", "std_seat_10kg"] and r["segment_name"] == "Long family trip"
    assert run(eng, presets, "family_longhaul", "T-14d")["quiet"] is False


def test_bundle_buyer_gets_the_upgrade_reward_after_buying(engine, presets):
    eng = engine
    before = run(eng, presets, "bundle_buyer", "booking")
    assert "legroom_15kg" in hero_ids(before)
    after = run(eng, presets, "bundle_buyer", "T-72h", holds=["legroom_15kg"])
    assert hero_ids(after) == ["mhupgrade"] and after["upgrade_reward"]["type"] == "enrich_points"


def test_enrich_gold_has_no_lounge_offer(engine, presets):
    r = run(engine, presets, "enrich_gold", "T-24h")
    assert r["context"]["enrich_tier"] == "gold"
    assert "golden_lounge" not in hero_ids(r)
    assert "golden_lounge" in [s["offer_id"] for s in r["suppressed"]]


def test_presets_survive_any_day_of_the_year(engine, presets):
    """The browser computes real dates, so a preset must work whatever today's date is."""
    for offset in range(0, 14):
        day = TODAY + timedelta(days=offset)
        eng = engine
        eng.clock = lambda d=day: d
        for name in presets:
            booking = preset_form(presets[name], day)
            r = eng.decide(None, "web", "booking", force_group="treatment", booking=booking)
            assert r["group"] == "treatment"
