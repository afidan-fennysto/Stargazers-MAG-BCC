"""Right Product: the stock gate runs before ranking and the next-best offer takes over."""

from conftest import base_pnr, hero_ids


def decide(eng, **kw):
    return eng.decide("T1", "web", "booking", force_group="treatment", **kw)


def test_in_stock_top_pick_is_extra_legroom(make_engine):
    eng = make_engine([base_pnr()])
    assert hero_ids(decide(eng))[0] == "extra_legroom_seat"


def test_sold_out_legroom_is_removed_and_next_best_takes_over(make_engine):
    eng = make_engine([base_pnr()], stock_default={"extra_legroom": 0, "preferred_seat": 20})
    r = decide(eng)
    assert "extra_legroom_seat" not in hero_ids(r)
    assert hero_ids(r) == ["preferred_seat", "baggage_10kg"]
    assert "extra_legroom_seat" in r["removed_by_stock"]


def test_swapped_in_offer_is_flagged_as_promoted(make_engine):
    eng = make_engine([base_pnr()], stock_default={"extra_legroom": 0, "preferred_seat": 20})
    heroes = {h["offer_id"]: h for h in decide(eng)["hero"]}
    assert heroes["baggage_10kg"]["promoted_after_stock_gate"] is True
    assert heroes["preferred_seat"]["promoted_after_stock_gate"] is False


def test_sold_out_bundles_that_contain_legroom_are_removed_too(make_engine):
    eng = make_engine([base_pnr()], stock_default={"extra_legroom": 0})
    r = decide(eng)
    drawer_ids = [c["offer_id"] for c in r["drawer"]]
    assert "legroom_15kg" not in drawer_ids
    assert "legroom_lounge" not in drawer_ids
    assert {"legroom_15kg", "legroom_lounge"} <= set(r["removed_by_stock"])


def test_demo_override_beats_the_inventory(make_engine):
    eng = make_engine([base_pnr()])  # inventory says 6 left
    r = decide(eng, stock_override={"extra_legroom": 0})
    assert "extra_legroom_seat" not in hero_ids(r)


def test_shipped_fixture_flight_mh1106_has_no_legroom(engine):
    r = engine.decide("DEMO04", "web", "booking")
    assert "extra_legroom_seat" not in hero_ids(r)
    assert "preferred_seat" in hero_ids(r)
    assert "baggage_10kg" in hero_ids(r)


def test_nothing_in_the_drawer_is_out_of_stock(make_engine):
    eng = make_engine([base_pnr()], stock_default={"extra_legroom": 0, "golden_lounge": 0})
    drawer_ids = [c["offer_id"] for c in decide(eng)["drawer"]]
    for sold_out in ("extra_legroom_seat", "golden_lounge", "lounge_3h", "legroom_lounge", "legroom_15kg"):
        assert sold_out not in drawer_ids
