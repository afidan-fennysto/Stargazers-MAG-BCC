"""A/B assignment (80/20) and the Control response (today's static checkout)."""

from conftest import base_pnr

from ports.mock import HashExperimentAssigner


def test_split_is_about_80_20():
    assigner = HashExperimentAssigner(80)
    groups = [assigner.assign(f"P-{i}") for i in range(10_000)]
    treatment_share = groups.count("treatment") / len(groups)
    assert 0.78 <= treatment_share <= 0.82


def test_same_passenger_always_gets_the_same_group():
    assigner = HashExperimentAssigner(80)
    assert len({assigner.assign("P-DEMO01") for _ in range(50)}) == 1


def test_all_demo_passengers_are_in_treatment(engine):
    for pnr in ("DEMO01", "DEMO02", "DEMO03", "DEMO04", "DEMO05", "DEMO06"):
        assert engine.decide(pnr, "web", "booking")["group"] == "treatment"


def test_control_returns_the_eight_static_cards_in_order(make_engine):
    eng = make_engine([base_pnr()])
    r = eng.decide("T1", "web", "booking", force_group="control")
    assert r["group"] == "control"
    assert r["hero"] == []
    assert [c["offer_id"] for c in r["drawer"]] == [
        "extra_baggage", "seats", "std_seat_10kg", "legroom_lounge", "golden_lounge",
        "legroom_15kg", "special_assistance", "meals", "klia_ekspres",
    ]


def test_control_ignores_stock_and_suppression(make_engine):
    eng = make_engine([base_pnr(cabin="business")], stock_default={"extra_legroom": 0})
    r = eng.decide("T1", "web", "T-24h", force_group="control")
    ids = [c["offer_id"] for c in r["drawer"]]
    assert "golden_lounge" in ids and "legroom_15kg" in ids  # static page shows everything


def test_control_gets_no_personalised_email(make_engine):
    eng = make_engine([base_pnr()])
    r = eng.decide("T1", "email", "T-24h", force_group="control")
    assert r["quiet"] is True and r["hero"] == [] and r["drawer"] == []


def test_prices_on_the_static_cards_match_the_checkout_screenshots(make_engine):
    eng = make_engine([base_pnr()])
    cards = {c["offer_id"]: c for c in
             eng.decide("T1", "web", "booking", force_group="control")["drawer"]}
    assert cards["extra_baggage"]["from_myr"] == 136.00
    assert cards["std_seat_10kg"]["from_myr"] == 183.00
    assert cards["legroom_lounge"]["from_myr"] == 409.00
    assert cards["golden_lounge"]["from_myr"] == 299.00
    assert cards["legroom_15kg"]["from_myr"] == 399.00
    assert cards["klia_ekspres"]["from_myr"] == 50.00
    assert cards["seats"]["price_note"] == "Included"
    assert cards["special_assistance"]["price_note"] == "Included"
    assert cards["meals"]["price_note"] == "Included"
    # every service card carries an image for the new UI
    assert all(c["image"] for c in cards.values())
