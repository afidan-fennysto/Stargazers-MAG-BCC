"""Features added after the 2026-12-03 mentor review meeting (M4..M20).

Several of these cover ILLUSTRATIVE, demo-only behaviour (child offers, group
offers, partner/capacity suppression, extra channels, Business sub-fares). The
values are placeholders pending the mentor's real answers; the tests pin the
behaviour so a later correction is a one-line config change, not a surprise.
"""

from datetime import date

from conftest import base_pnr, hero_ids, suppressed_ids

TODAY = date(2026, 12, 1)


def decide(eng, pnr_id="T1", stage="booking", channel="web", **kw):
    return eng.decide(pnr_id, channel, stage, force_group="treatment", **kw)


def booking_form(**over):
    form = {
        "origin": "KUL", "destination": "NRT", "departure_date": "2026-12-31",
        "adults": 1, "children": 0, "infants": 0, "fare": "value",
        "contact_email": "someone@gmail.com",
    }
    form.update(over)
    return form


def run_form(eng, stage="booking", channel="web", **over):
    return eng.decide(None, channel, stage, force_group="treatment", booking=booking_form(**over))


# --- M4 / M15: features and multi-category -----------------------------------
def test_context_carries_a_feature_list(make_engine):
    eng = make_engine([base_pnr()])
    r = decide(eng)
    assert isinstance(r["features"], list) and r["features"]


def test_a_traveller_can_hold_several_features_at_once(make_engine):
    # Short work trip, Enrich Silver: work_email + short_flight + enrich_member + weekday_trip.
    eng = make_engine([base_pnr(enrich_id="E-S")],
                      profile={"E-S": {"enrich_tier": "silver", "past_purchases": []}})
    labels = decide(eng)["features"]
    assert "Work email" in labels
    assert "Short flight" in labels
    assert "Enrich frequent flyer member" in labels


def test_segment_is_still_derived_and_matches_the_old_five(make_engine):
    cases = [
        (dict(duration_hours=1.0, email_type="company"), "S1"),
        (dict(duration_hours=2.5, email_type="personal", travel_days="weekend"), "S2"),
        (dict(duration_hours=7.0, email_type="company"), "S3"),
        (dict(duration_hours=7.0, party="family", email_type="personal"), "S4"),
        (dict(duration_hours=8.0, connecting_at_klia=True), "S5"),
    ]
    for overrides, expected in cases:
        eng = make_engine([base_pnr(**overrides)])
        assert decide(eng)["segment"] == expected, overrides


# --- M5 / M10: soft fallback -------------------------------------------------
def test_soft_fallback_shows_one_gentle_card_when_otherwise_quiet(make_engine):
    eng = make_engine([base_pnr(email_type="personal", travel_days="weekend", duration_hours=2.5)])
    r = decide(eng, stage="booking")
    assert r["soft"] is True
    assert len(r["hero"]) == 1 and r["hero"][0]["soft"] is True
    assert r["hero"][0]["soft_label"]


def test_soft_fallback_never_fires_on_a_push_channel(make_engine):
    eng = make_engine([base_pnr(email_type="personal", travel_days="weekend", duration_hours=2.5)])
    r = decide(eng, stage="booking", channel="email")
    assert r["soft"] is False and r["quiet"] is True and r["hero"] == []


def test_soft_fallback_does_not_fire_when_a_stage_does_not_apply(make_engine):
    # pre_landing for a non-transit passenger: the stage genuinely does not
    # apply, so staying silent is correct and no soft card is invented.
    eng = make_engine([base_pnr()])
    r = decide(eng, stage="pre_landing")
    assert r["soft"] is False and r["quiet"] is True


# --- M11 / M16: child offers -------------------------------------------------
def test_child_offer_appears_when_a_child_is_travelling(make_engine):
    eng = make_engine([base_pnr(party="family", has_child=True, duration_hours=7.0,
                                email_type="personal", travel_days="weekend")])
    ids = hero_ids(decide(eng)) + [c["offer_id"] for c in decide(eng)["drawer"]]
    assert "child_meal" in ids


def test_child_offer_is_suppressed_without_a_child(make_engine):
    eng = make_engine([base_pnr(party="solo_adult", has_child=False)])
    assert "child_meal" in suppressed_ids(decide(eng))


# --- M16: group of adults ----------------------------------------------------
def test_group_of_adults_sees_seats_together(make_engine):
    eng = make_engine([base_pnr(party="adult_group", has_infant=False, has_child=False)])
    r = decide(eng)
    ids = hero_ids(r) + [c["offer_id"] for c in r["drawer"]]
    assert "seats_together" in ids


# --- M17: partner destinations ----------------------------------------------
def test_ride_offer_removed_where_there_is_no_partner(make_engine):
    # journify_ride is a partner offer; a destination not in the partner list
    # suppresses it with a clear reason.
    eng = make_engine([base_pnr(route="KUL-PEN")])
    r = decide(eng, stage="arrival")
    assert "journify_ride" in suppressed_ids(r)
    label = [s for s in r["suppressed"] if s["offer_id"] == "journify_ride"][0]["label"]
    assert "partner" in label.lower()


def test_ride_offer_kept_where_there_is_a_partner(make_engine):
    eng = make_engine([base_pnr(route="KUL-NRT")])
    assert "journify_ride" not in suppressed_ids(decide(eng, stage="arrival"))


# --- M16: capacity (cannot be fulfilled) ------------------------------------
def test_seat_offers_suppressed_when_the_flight_is_nearly_full(make_engine):
    eng = make_engine([base_pnr(seats_left=1)])
    r = decide(eng)
    assert "extra_legroom_seat" in suppressed_ids(r)
    label = [s for s in r["suppressed"] if s["offer_id"] == "extra_legroom_seat"][0]["label"]
    assert "full" in label.lower()


# --- M9: Fare Freeze should not show on every booking ------------------------
def test_fare_freeze_shows_for_a_far_ahead_changeable_fare(make_engine):
    eng = make_engine()
    r = eng.fare_freeze(booking_form(fare="value"))
    assert r["show"] is True


def test_fare_freeze_hidden_for_a_last_minute_booking(make_engine):
    eng = make_engine()
    soon = eng.fare_freeze(booking_form(fare="value", departure_date="2026-12-03"))
    assert soon["show"] is False


def test_fare_freeze_hidden_for_a_flexible_fare(make_engine):
    eng = make_engine()
    r = eng.fare_freeze(booking_form(fare="flex"))
    assert r["show"] is False


# --- M8: Business sub-fares (illustrative) -----------------------------------
def test_business_subfares_are_accepted(make_engine):
    eng = make_engine()
    for fare in ("business_saver", "business_flex"):
        r = run_form(eng, fare=fare)
        assert r["context"]["cabin"] == "business"


def test_upgrade_popup_not_shown_for_business_subfares(make_engine):
    eng = make_engine()
    out = eng.flight_popup(booking_form(fare="business_flex"), leg="departing",
                           chosen_fare="business_flex")
    assert out["show"] is False


# --- M20: extra delivery channels (illustrative) -----------------------------
def test_whatsapp_and_sms_are_push_channels(make_engine):
    eng = make_engine([base_pnr()])
    for channel in ("whatsapp", "sms", "push"):
        r = decide(eng, stage="T-24h", channel=channel)
        # push channels send the top 1-2 only, no drawer
        assert r["drawer"] == []
