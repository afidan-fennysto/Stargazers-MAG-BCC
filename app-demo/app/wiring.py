"""Wiring: the one place that decides which adapter fills which port.

MVP: every port gets a mock adapter that reads files from config/ and fixtures/.
FINALS: swap the mock for the real adapter in ports/finals.py right here.
"""

import json
from datetime import date
from pathlib import Path
from typing import Callable

from app.engine import Engine
from app.ranker import RuleRanker
from app.travel import TravelData
from ports.mock import (
    EnrichPointsRewardService,
    HashExperimentAssigner,
    JsonlEventSink,
    MockInventoryProvider,
    MockPnrProvider,
    MockProfileProvider,
)

BASE_DIR = Path(__file__).resolve().parent.parent  # the app-demo/ folder


def load_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def build_engine(events_path: Path | None = None, base_dir: Path = BASE_DIR,
                 clock: Callable[[], date] = date.today) -> tuple[Engine, MockPnrProvider]:
    rules = load_json(base_dir / "config" / "rules.json")
    offers = load_json(base_dir / "config" / "offers.json")["offers"]

    pnrs = MockPnrProvider.from_file(base_dir / "fixtures" / "pnrs.json")
    engine = Engine(
        rules=rules,
        offers=offers,
        pnrs=pnrs,
        inventory=MockInventoryProvider.from_file(base_dir / "fixtures" / "stock.json"),
        profiles=MockProfileProvider.from_file(base_dir / "fixtures" / "profiles.json"),
        ranker=RuleRanker(rules),
        assigner=HashExperimentAssigner(rules["treatment_pct"]),
        sink=JsonlEventSink(events_path or base_dir / "out" / "events.jsonl"),
        reward=EnrichPointsRewardService(
            bundle_offer_ids={o["id"] for o in offers if o["bundle"]},
            message=rules["reward"]["message"],
        ),
        travel=TravelData.from_file(base_dir / "fixtures" / "travel.json"),
        clock=clock,
    )
    return engine, pnrs
