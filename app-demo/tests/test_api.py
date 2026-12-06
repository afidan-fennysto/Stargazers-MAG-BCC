"""API contract: response shape, channel behaviour, errors, events."""

import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(events_path=tmp_path / "events.jsonl")), tmp_path / "events.jsonl"


def post_decide(client, **body):
    body.setdefault("pnr_id", "DEMO01")
    return client.post("/decide", json=body)


def test_decide_returns_the_documented_fields(client):
    c, _ = client
    r = post_decide(c, channel="web", stage="booking")
    assert r.status_code == 200
    body = r.json()
    for key in ("decision_id", "group", "segment", "quiet", "quiet_reason",
                "hero", "drawer", "suppressed", "removed_by_stock", "upgrade_reward", "stage", "channel"):
        assert key in body, key
    hero = body["hero"][0]
    for key in ("offer_id", "title", "from_myr", "bundle", "reason"):
        assert key in hero, key


def test_web_returns_hero_and_drawer(client):
    c, _ = client
    body = post_decide(c, channel="web").json()
    assert body["hero"] and body["drawer"]


def test_email_returns_hero_only(client):
    c, _ = client
    body = post_decide(c, channel="email", stage="T-24h").json()
    assert body["hero"] and body["drawer"] == []


def test_unknown_pnr_is_404_with_a_clear_message(client):
    c, _ = client
    r = post_decide(c, pnr_id="NOPE99")
    assert r.status_code == 404
    assert "NOPE99" in r.json()["detail"]


def test_unknown_stage_and_channel_are_422(client):
    c, _ = client
    assert post_decide(c, stage="T-1h").status_code == 422
    assert post_decide(c, channel="fax").status_code == 422
    assert post_decide(c, force_group="maybe").status_code == 422


def test_scenarios_lists_six_demo_passengers(client):
    c, _ = client
    data = c.get("/scenarios").json()
    assert len(data) == 6
    assert {"pnr_id", "title", "blurb", "expected"} <= set(data[0])


def test_stages_lists_all_stages(client):
    c, _ = client
    ids = [s["id"] for s in c.get("/stages").json()]
    assert ids == ["booking", "T-14d", "T-72h", "T-24h", "pre_landing", "arrival"]


def test_demo_economics_exposes_the_illustrative_attach_rates(client):
    # The compare view reads these to show the counterfactual revenue delta (3E.1).
    c, _ = client
    data = c.get("/demo-economics").json()
    assert 0 <= data["baseline_attach_rate"] <= 1
    assert 0 <= data["recommended_attach_rate"] <= 1
    # a recommended pick must be modelled as more likely to sell than a buried one
    assert data["recommended_attach_rate"] > data["baseline_attach_rate"]


def test_quiet_is_a_normal_response_not_an_error(client):
    # A deliberately-quiet case must be a normal 200, not an error. On a push
    # channel (email) the weekend shopper at booking stays fully silent (the
    # web channel would instead show one soft fallback card, see test_timing).
    c, _ = client
    r = post_decide(c, pnr_id="DEMO02", channel="email", stage="booking")
    assert r.status_code == 200
    body = r.json()
    assert body["quiet"] is True and body["quiet_reason"]


def test_events_are_written_and_dismissal_takes_effect(client):
    c, events_file = client
    first = post_decide(c, stage="T-24h").json()
    assert first["hero"][0]["offer_id"] == "golden_lounge"
    r = c.post("/events", json={"pnr_id": "DEMO01", "offer_id": "golden_lounge", "type": "dismissed",
                                "decision_id": first["decision_id"], "stage": "T-24h"})
    assert r.status_code == 200
    again = post_decide(c, stage="T-24h").json()
    assert "golden_lounge" not in [h["offer_id"] for h in again["hero"]]
    lines = [json.loads(line) for line in events_file.read_text(encoding="utf-8").splitlines()]
    assert any(e["type"] == "dismissed" and e["offer_id"] == "golden_lounge" for e in lines)
    assert any(e["type"] == "decision" for e in lines)


def test_bad_event_type_is_422(client):
    c, _ = client
    r = c.post("/events", json={"pnr_id": "DEMO01", "offer_id": "golden_lounge", "type": "teleported"})
    assert r.status_code == 422


def test_reset_clears_the_state(client):
    c, _ = client
    c.post("/events", json={"pnr_id": "DEMO01", "offer_id": "golden_lounge", "type": "dismissed"})
    assert c.post("/reset").status_code == 200
    body = post_decide(c, stage="T-24h").json()
    assert body["hero"][0]["offer_id"] == "golden_lounge"


def test_demo_page_is_served(client):
    c, _ = client
    r = c.get("/")
    assert r.status_code == 200
    assert "illustrative" in r.text.lower()


def test_missing_pnr_field_gives_422_naming_the_field(tmp_path):
    from app.engine import Engine  # noqa: F401  (documenting what is under test)
    from conftest import base_pnr
    from ports.mock import MockPnrProvider

    broken = base_pnr()
    del broken["party"]
    with pytest.raises(ValueError, match="missing field 'party'"):
        MockPnrProvider([broken]).get_pnr("T1")
