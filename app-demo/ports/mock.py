"""Mock adapters: the MVP versions of every port. They read fake JSON data."""

import hashlib
import json
import time
from pathlib import Path

from ports.interfaces import (
    EventSink,
    ExperimentAssigner,
    InventoryProvider,
    PnrProvider,
    ProfileProvider,
    RewardService,
)

# Fields every PNR must have. A missing one gives a clear error (HTTP 422).
REQUIRED_PNR_FIELDS = [
    "pnr_id", "passenger_id", "enrich_id", "flight_id", "duration_hours",
    "party", "has_infant", "email_type", "travel_days", "cabin",
    "connecting_at_klia", "booking_lead_days", "holds",
]


class MockPnrProvider(PnrProvider):
    def __init__(self, pnrs: list[dict]):
        self._pnrs = {p["pnr_id"]: p for p in pnrs}

    @classmethod
    def from_file(cls, path: Path) -> "MockPnrProvider":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["pnrs"])

    def get_pnr(self, pnr_id: str) -> dict:
        pnr = self._pnrs[pnr_id]  # KeyError if unknown
        for field in REQUIRED_PNR_FIELDS:
            if field not in pnr:
                raise ValueError(f"PNR '{pnr_id}' is missing field '{field}'")
        return pnr

    def list_scenarios(self) -> list[dict]:
        """Demo only (not part of the port): the passengers shown in the demo page."""
        out = []
        for pnr in self._pnrs.values():
            if "scenario" in pnr:
                out.append({"pnr_id": pnr["pnr_id"], **pnr["scenario"]})
        return out


class MockInventoryProvider(InventoryProvider):
    def __init__(self, default: dict, flights: dict):
        self._default = default
        self._flights = flights

    @classmethod
    def from_file(cls, path: Path) -> "MockInventoryProvider":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data.get("default", {}), data.get("flights", {}))

    def get_stock(self, flight_id: str, inventory_key: str) -> int:
        flight = self._flights.get(flight_id, {})
        if inventory_key in flight:
            return flight[inventory_key]
        return self._default.get(inventory_key, 999)


class MockProfileProvider(ProfileProvider):
    def __init__(self, default: dict, profiles: dict):
        self._default = default
        self._profiles = profiles

    @classmethod
    def from_file(cls, path: Path) -> "MockProfileProvider":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["default"], data["profiles"])

    def get_profile(self, enrich_id: str) -> dict:
        return self._profiles.get(enrich_id, self._default)


class HashExperimentAssigner(ExperimentAssigner):
    """80/20 split. Hashing the passenger ID means the same passenger always
    lands in the same group, with no database. (Python's built-in hash() is not
    used because it changes between runs.)"""

    def __init__(self, treatment_pct: int = 80):
        self._treatment_pct = treatment_pct

    def assign(self, passenger_id: str) -> str:
        digest = hashlib.sha256(passenger_id.encode("utf-8")).hexdigest()
        bucket = int(digest, 16) % 100
        return "treatment" if bucket < self._treatment_pct else "control"


class JsonlEventSink(EventSink):
    """Appends one JSON object per line to a file (out/events.jsonl)."""

    def __init__(self, path: Path):
        self._path = Path(path)

    def record(self, event: dict) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **event})
        with self._path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


class EnrichPointsRewardService(RewardService):
    """Returns the Enrich Points message when the passenger holds a pre-bought bundle."""

    def __init__(self, bundle_offer_ids: set[str], message: str):
        self._bundle_ids = bundle_offer_ids
        self._message = message

    def upgrade_reward(self, pnr: dict) -> dict | None:
        held_bundles = [o for o in pnr.get("holds", []) if o in self._bundle_ids]
        if not held_bundles:
            return None
        return {"type": "enrich_points", "message": self._message, "bundles": held_bundles}
