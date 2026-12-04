"""Right People: segments and the suppression rules."""

from conftest import base_pnr, hero_ids, suppressed_ids


def decide(eng, pnr_id="T1", stage="booking", channel="web", **kw):
    return eng.decide(pnr_id, channel, stage, force_group="treatment", **kw)


def test_solo_adult_without_infant_hides_baby_options(make_engine):
    eng = make_engine([base_pnr(party="solo_adult", has_infant=False)])
    assert "infant_options" in suppressed_ids(decide(eng))


def test_family_with_infant_keeps_baby_options(make_engine):
    eng = make_engine([base_pnr(party="family", has_infant=True, duration_hours=7.0,
                                email_type="personal", travel_days="weekend")])
    assert "infant_options" not in suppressed_ids(decide(eng))


def test_business_cabin_hides_lounge_offers(make_engine):
    eng = make_engine([base_pnr(cabin="business")])
    r = decide(eng, stage="T-24h")
    assert {"golden_lounge", "lounge_3h", "legroom_lounge"} <= set(suppressed_ids(r))
    assert "golden_lounge" not in hero_ids(r)
    assert "golden_lounge" not in [c["offer_id"] for c in r["drawer"]]


def test_gold_member_hides_lounge_offers(make_engine):
    eng = make_engine([base_pnr(enrich_id="E-GOLD")],
                      profile={"E-GOLD": {"enrich_tier": "gold", "past_purchases": []}})
    r = decide(eng, stage="T-24h")
    assert "golden_lounge" in suppressed_ids(r)
    assert "golden_lounge" not in hero_ids(r)


def test_silver_member_still_sees_lounge(make_engine):
    eng = make_engine([base_pnr(enrich_id="E-SIL")],
                      profile={"E-SIL": {"enrich_tier": "silver", "past_purchases": []}})
    r = decide(eng, stage="T-24h")
    assert "golden_lounge" in hero_ids(r)


def test_company_email_hides_holiday_promo(make_engine):
    eng = make_engine([base_pnr(email_type="company")])
    assert "holiday_promo" in suppressed_ids(decide(eng))


def test_short_weekday_trip_hides_holiday_promo_even_with_personal_email(make_engine):
    eng = make_engine([base_pnr(email_type="personal", travel_days="weekday")])
    assert "holiday_promo" in suppressed_ids(decide(eng))


def test_personal_email_long_weekend_trip_keeps_holiday_promo(make_engine):
    eng = make_engine([base_pnr(email_type="personal", travel_days="weekend", duration_hours=7.0)])
    assert "holiday_promo" not in suppressed_ids(decide(eng))


def test_already_held_offer_is_removed_everywhere(make_engine):
    eng = make_engine([base_pnr(holds=["preferred_seat"])])
    r = decide(eng)
    held = [s for s in r["suppressed"] if s["offer_id"] == "preferred_seat"]
    assert held and held[0]["rule"] == "already_held"
    assert held[0]["label"] == "Passenger already holds this add-on"
    assert held[0]["title"] == "Preferred seat"
    assert "preferred_seat" not in hero_ids(r)
    assert "preferred_seat" not in [c["offer_id"] for c in r["drawer"]]


def test_a_held_bundle_also_covers_the_offers_inside_it(make_engine):
    eng = make_engine([base_pnr(holds=["legroom_15kg"])])
    r = decide(eng)
    removed = {s["offer_id"]: s["label"] for s in r["suppressed"]}
    assert removed["legroom_15kg"] == "Passenger already holds this add-on"
    assert removed["extra_legroom_seat"] == "Already included in a bundle the passenger holds"
    assert "extra_legroom_seat" not in hero_ids(r)
    assert "extra_legroom_seat" not in [c["offer_id"] for c in r["drawer"]]


def test_every_suppression_has_a_reason_logged(make_engine):
    eng = make_engine([base_pnr()])
    for entry in decide(eng)["suppressed"]:
        assert entry["rule"] and entry["label"]


def test_segments(make_engine):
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
