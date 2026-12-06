"""Dynamic Timing: stages, lead-time rules, frequency cap and dismissals."""

from conftest import base_pnr, hero_ids


def decide(eng, stage="booking", channel="web", pnr_id="T1", **kw):
    return eng.decide(pnr_id, channel, stage, force_group="treatment", **kw)


# --- the four stages -------------------------------------------------------
def test_short_work_trip_gets_lounge_at_t24h(make_engine):
    eng = make_engine([base_pnr()])
    assert hero_ids(decide(eng, "T-24h"))[0] == "golden_lounge"


def test_short_work_trip_gets_mhupgrade_at_t72h(make_engine):
    eng = make_engine([base_pnr()])
    assert hero_ids(decide(eng, "T-72h")) == ["mhupgrade"]


def test_arrival_offers_a_ride(make_engine):
    eng = make_engine([base_pnr()])
    assert hero_ids(decide(eng, "arrival")) == ["journify_ride"]


def test_weekend_shopper_no_priority_at_booking_but_a_soft_option_on_web(make_engine):
    # M5/M10: the booking stage is deliberately quiet for a weekend shopper
    # (no pushed hero), but on a pull channel the demo surfaces one gentle,
    # clearly-labelled "available, not a priority" suggestion instead of looking
    # broken. The baggage reminder still arrives at T-24h.
    eng = make_engine([base_pnr(email_type="personal", travel_days="weekend", duration_hours=2.5)])
    booking = decide(eng, "booking")
    assert len(booking["hero"]) == 1
    assert booking["soft"] is True
    assert booking["hero"][0]["soft"] is True
    assert booking["hero"][0]["soft_label"]
    assert booking["drawer"], "quiet must not hide the drawer on pull channels"
    assert hero_ids(decide(eng, "T-24h")) == ["baggage_10kg"]


def test_weekend_shopper_stays_silent_at_booking_on_push_channels(make_engine):
    # A soft card is a pull-channel courtesy only. A push channel (email) must
    # still stay fully silent: deliberate quiet means no pushed message.
    eng = make_engine([base_pnr(email_type="personal", travel_days="weekend", duration_hours=2.5)])
    booking = decide(eng, "booking", channel="email")
    assert booking["quiet"] is True and booking["hero"] == []
    assert booking["soft"] is False
    assert booking["quiet_reason"]


# --- lead-time rules --------------------------------------------------------
def test_late_booker_skips_t72h(make_engine):
    eng = make_engine([base_pnr(booking_lead_days=1)])
    r = decide(eng, "T-72h")
    assert r["quiet"] is True
    assert "48 hours" in r["quiet_reason"]


def test_late_booker_gets_lounge_and_upgrade_at_booking(make_engine):
    eng = make_engine([base_pnr(booking_lead_days=1)])
    ids = hero_ids(decide(eng, "booking"))
    assert "golden_lounge" in ids or "mhupgrade" in ids


def test_normal_booker_does_not_get_lounge_at_booking(make_engine):
    eng = make_engine([base_pnr(booking_lead_days=20)])
    assert "golden_lounge" not in hero_ids(decide(eng, "booking"))


def test_early_booker_gets_t14d_trip_prep(make_engine):
    eng = make_engine([base_pnr(booking_lead_days=120)])
    r = decide(eng, "T-14d")
    assert r["quiet"] is False and r["hero"]


def test_normal_booker_is_skipped_at_t14d(make_engine):
    eng = make_engine([base_pnr(booking_lead_days=20)])
    r = decide(eng, "T-14d")
    assert r["quiet"] is True and "early bookers" in r["quiet_reason"]


def test_klia_transit_lounge_pass_before_landing(make_engine):
    eng = make_engine([base_pnr(connecting_at_klia=True, duration_hours=8.0, email_type="personal")])
    assert hero_ids(decide(eng, "pre_landing")) == ["lounge_3h"]


def test_pre_landing_stage_is_ignored_for_non_transit(make_engine):
    eng = make_engine([base_pnr()])
    assert decide(eng, "pre_landing")["quiet"] is True


# --- anti-spam --------------------------------------------------------------
def test_frequency_cap_stops_the_third_email_in_a_stage(make_engine):
    eng = make_engine([base_pnr()])
    assert decide(eng, "T-24h", "email")["quiet"] is False
    assert decide(eng, "T-24h", "email")["quiet"] is False
    third = decide(eng, "T-24h", "email")
    assert third["quiet"] is True and "limit" in third["quiet_reason"].lower()


def test_frequency_cap_is_per_stage(make_engine):
    eng = make_engine([base_pnr()])
    for _ in range(2):
        decide(eng, "T-24h", "email")
    assert decide(eng, "arrival", "email")["quiet"] is False


def test_frequency_cap_does_not_apply_to_pull_channels(make_engine):
    eng = make_engine([base_pnr()])
    for _ in range(5):
        assert decide(eng, "T-24h", "web")["quiet"] is False


def test_dismissed_offer_is_not_promoted_again(make_engine):
    eng = make_engine([base_pnr()])
    first = decide(eng, "T-24h")
    assert hero_ids(first)[0] == "golden_lounge"
    eng.record_event("T1", "golden_lounge", "dismissed")
    again = decide(eng, "T-24h")
    assert "golden_lounge" not in hero_ids(again)


def test_dismissed_offer_stays_reachable_in_the_drawer(make_engine):
    eng = make_engine([base_pnr()])
    eng.record_event("T1", "golden_lounge", "dismissed")
    again = decide(eng, "T-24h")
    assert "golden_lounge" in [c["offer_id"] for c in again["drawer"]]


def test_reset_clears_cap_and_dismissals(make_engine):
    eng = make_engine([base_pnr()])
    for _ in range(3):
        decide(eng, "T-24h", "email")
    eng.record_event("T1", "golden_lounge", "dismissed")
    eng.state.reset()
    assert hero_ids(decide(eng, "T-24h", "email"))[0] == "golden_lounge"


# --- hero rules --------------------------------------------------------------
def test_never_more_than_two_heroes(engine):
    for s in ("booking", "T-14d", "T-72h", "T-24h", "pre_landing", "arrival"):
        for pnr in ("DEMO01", "DEMO02", "DEMO03", "DEMO04", "DEMO05", "DEMO06"):
            assert len(engine.decide(pnr, "web", s)["hero"]) <= 2


def test_all_other_offers_stay_in_the_drawer(engine):
    r = engine.decide("DEMO01", "web", "booking")
    hero = {h["offer_id"] for h in r["hero"]}
    drawer = {c["offer_id"] for c in r["drawer"]}
    assert hero.isdisjoint(drawer)
    assert "extra_baggage" in drawer and "klia_ekspres" in drawer
