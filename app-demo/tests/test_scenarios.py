"""The five scenarios from the mentor brief (plus the bundle-holder one),
checked against the actions the brief lists."""

from conftest import hero_ids, suppressed_ids


def test_corporate_hop_front_seat_at_booking_and_lounge_at_t24h(engine):
    booking = engine.decide("DEMO01", "web", "booking")
    assert hero_ids(booking)[0] == "extra_legroom_seat"
    assert hero_ids(engine.decide("DEMO01", "web", "T-24h"))[0] == "golden_lounge"


def test_corporate_hop_hides_family_and_holiday_promos(engine):
    r = engine.decide("DEMO01", "web", "booking")
    assert {"infant_options", "holiday_promo"} <= set(suppressed_ids(r))
    assert "holiday_promo" not in hero_ids(r)


def test_weekend_shopper_no_priority_at_booking_then_10kg_at_t24h(engine):
    # M5/M10: no pushed priority at booking, but the web demo shows one soft,
    # clearly-labelled "available, not a priority" suggestion so it does not
    # look broken. Email stays fully silent. The baggage reminder is at T-24h.
    web = engine.decide("DEMO02", "web", "booking")
    assert web["soft"] is True and len(web["hero"]) == 1 and web["hero"][0]["soft"] is True
    assert engine.decide("DEMO02", "email", "booking")["quiet"] is True
    assert hero_ids(engine.decide("DEMO02", "web", "T-24h")) == ["baggage_10kg"]


def test_klia_transit_gets_the_3h_lounge_pass_before_landing(engine):
    r = engine.decide("DEMO03", "web", "pre_landing")
    assert hero_ids(r) == ["lounge_3h"]
    assert r["segment"] == "S5"


def test_sold_out_legroom_swaps_to_preferred_seat_or_10kg_baggage(engine):
    r = engine.decide("DEMO04", "web", "booking")
    assert "extra_legroom_seat" not in hero_ids(r)
    assert set(hero_ids(r)) <= {"preferred_seat", "baggage_10kg"} and hero_ids(r)
    assert "extra_legroom_seat" in r["removed_by_stock"]


def test_family_gets_seats_together_and_a_discounted_bundle(engine):
    r = engine.decide("DEMO05", "web", "booking")
    assert hero_ids(r) == ["seats_together", "std_seat_10kg"]
    bundle = [h for h in r["hero"] if h["offer_id"] == "std_seat_10kg"][0]
    assert bundle["discount_pct"] == 15
    assert bundle["offer_price_myr"] == 155.55  # 183.00 less 15%
    # a meal upgrade is offered to the family too, in the full list
    assert "meal_upgrade" in [c["offer_id"] for c in r["drawer"]]


def test_family_early_booker_gets_the_t14d_step(engine):
    assert engine.decide("DEMO05", "web", "T-14d")["quiet"] is False


def test_bundle_holder_gets_upgrade_with_reward(engine):
    r = engine.decide("DEMO06", "web", "T-72h")
    assert hero_ids(r) == ["mhupgrade"]
    assert r["upgrade_reward"]["type"] == "enrich_points"
    assert "legroom_15kg" in r["upgrade_reward"]["bundles"]


def test_no_reward_when_the_passenger_holds_no_bundle(engine):
    r = engine.decide("DEMO01", "web", "T-72h")
    assert hero_ids(r) == ["mhupgrade"]
    assert r["upgrade_reward"] is None
