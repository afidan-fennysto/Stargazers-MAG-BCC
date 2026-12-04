"""Ports: the seven doors between the middleware and the outside world.

Why they exist: the decision logic (filter, stock gate, ranker, timing) never
talks to Altea, MABEL or any other MAG system directly. It only calls these
interfaces. In the MVP each one is filled by a mock that reads a JSON file
(see mock.py). In the finals each one would be filled by a real adapter
(see finals.py) and the decision logic would not change.
"""

from abc import ABC, abstractmethod


class PnrProvider(ABC):
    """Reads a booking (PNR). FINALS: Amadeus Altea PNR API."""

    @abstractmethod
    def get_pnr(self, pnr_id: str) -> dict:
        """Return the booking as a dict. Raise KeyError if the PNR is unknown."""


class InventoryProvider(ABC):
    """Reads live stock. FINALS: Altea live seat and lounge inventory."""

    @abstractmethod
    def get_stock(self, flight_id: str, inventory_key: str) -> int:
        """Return how many units are left (0 means sold out)."""


class ProfileProvider(ABC):
    """Reads the customer profile. FINALS: MABEL (Databricks) daily batch by Enrich ID."""

    @abstractmethod
    def get_profile(self, enrich_id: str) -> dict:
        """Return {'enrich_tier': str, 'past_purchases': [offer ids]}."""


class Ranker(ABC):
    """Scores offers. MVP: weighted rules. FINALS: a trained model."""

    @abstractmethod
    def rank(self, context: dict, candidates: list[dict]) -> list[dict]:
        """Return [{'offer_id', 'score', 'reason', 'bundle'}] sorted best first."""


class ExperimentAssigner(ABC):
    """Splits passengers into the A/B groups. FINALS: MAG Analytics service."""

    @abstractmethod
    def assign(self, passenger_id: str) -> str:
        """Return 'treatment' or 'control'. Must be stable for the same passenger."""


class EventSink(ABC):
    """Stores what happened (views, clicks, buys). FINALS: telemetry into MABEL."""

    @abstractmethod
    def record(self, event: dict) -> None:
        """Store one event."""


class RewardService(ABC):
    """Rewards early bundle buyers who later upgrade. FINALS: Enrich Points hook
    or IATA Value Store credit (the mentor decides, see finding F4)."""

    @abstractmethod
    def upgrade_reward(self, pnr: dict) -> dict | None:
        """Return a reward dict, or None when the passenger gets no reward."""
