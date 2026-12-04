"""Shared test helpers.

`engine` uses the real config and fixtures (the shipped demo data).
`make_engine(pnrs=..., rules_patch=...)` builds an engine with your own fake
passengers, so a test can create exactly the situation it needs.
"""

import copy
from datetime import date

import pytest

from app.engine import Engine
from app.ranker import RuleRanker
from app.travel import TravelData
from app.wiring import BASE_DIR, build_engine, load_json

TODAY = date(2026, 12, 1)  # a Tuesday. Booking tests use this fixed "today".
from ports.mock import (
    EnrichPointsRewardService,
    HashExperimentAssigner,
    JsonlEventSink,
    MockInventoryProvider,
    MockPnrProvider,
    MockProfileProvider,
)


@pytest.fixture
def engine(tmp_path):
    eng, _ = build_engine(tmp_path / "events.jsonl", clock=lambda: TODAY)
    return eng


def base_pnr(**overrides) -> dict:
    """A plain short work trip. Override any field for the test."""
    pnr = {
        "pnr_id": "T1", "passenger_id": "P-T1", "enrich_id": "E-T1", "flight_id": "MH-T",
        "duration_hours": 1.0, "party": "solo_adult", "has_infant": False,
        "email_type": "company", "travel_days": "weekday", "cabin": "economy",
        "connecting_at_klia": False, "booking_lead_days": 20, "holds": [],
    }
    pnr.update(overrides)
    return pnr


@pytest.fixture
def make_engine(tmp_path):
    def _make(pnrs=None, profile=None, stock_default=None, rules_patch=None) -> Engine:
        rules = copy.deepcopy(load_json(BASE_DIR / "config" / "rules.json"))
        if rules_patch:
            rules.update(rules_patch)
        offers = load_json(BASE_DIR / "config" / "offers.json")["offers"]
        return Engine(
            rules=rules,
            offers=offers,
            pnrs=MockPnrProvider(pnrs or [base_pnr()]),
            inventory=MockInventoryProvider(stock_default or {"extra_legroom": 6, "preferred_seat": 20, "golden_lounge": 50}, {}),
            profiles=MockProfileProvider({"enrich_tier": "none", "past_purchases": []}, profile or {}),
            ranker=RuleRanker(rules),
            assigner=HashExperimentAssigner(rules["treatment_pct"]),
            sink=JsonlEventSink(tmp_path / "events.jsonl"),
            reward=EnrichPointsRewardService({o["id"] for o in offers if o["bundle"]}, rules["reward"]["message"]),
            travel=TravelData.from_file(BASE_DIR / "fixtures" / "travel.json"),
            clock=lambda: TODAY,
        )
    return _make


def hero_ids(response: dict) -> list[str]:
    return [h["offer_id"] for h in response["hero"]]


def suppressed_ids(response: dict) -> list[str]:
    return [s["offer_id"] for s in response["suppressed"]]
