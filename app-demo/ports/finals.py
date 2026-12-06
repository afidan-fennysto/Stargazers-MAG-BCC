"""FINALS placeholders. NOT implemented on purpose.

Rule from the spec (Requirement 15): a finals item gets an interface, a stub and
a roadmap line. Real implementation starts only if the team is selected for the
finals. Each class below shows which port it will fill and what MAG access it
needs. See also app-demo/docs/FINALS.md.
"""

from ports.interfaces import (
    EventSink,
    ExperimentAssigner,
    InventoryProvider,
    PnrProvider,
    ProfileProvider,
    Ranker,
    RewardService,
)


class AlteaPnrProvider(PnrProvider):
    """Needs: read access to Amadeus Altea PNR data through MAG's middleware API."""

    def get_pnr(self, pnr_id: str) -> dict:
        raise NotImplementedError("FINALS")


class AlteaInventoryProvider(InventoryProvider):
    """Needs: live seat and lounge inventory through the Altea API."""

    def get_stock(self, flight_id: str, inventory_key: str) -> int:
        raise NotImplementedError("FINALS")


class MabelProfileProvider(ProfileProvider):
    """Needs: access to the MABEL (Databricks) daily batch, looked up by Enrich ID."""

    def get_profile(self, enrich_id: str) -> dict:
        raise NotImplementedError("FINALS")


class TrainedModelRanker(Ranker):
    """Needs: pilot data to train on, and MLOps to serve the model."""

    def rank(self, context: dict, candidates: list[dict]) -> list[dict]:
        raise NotImplementedError("FINALS")


class AnalyticsExperimentAssigner(ExperimentAssigner):
    """Needs: MAG Commercial Analytics' experiment service (80/20 holdout)."""

    def assign(self, passenger_id: str) -> str:
        raise NotImplementedError("FINALS")


class MabelEventSink(EventSink):
    """Needs: a telemetry pipeline into MABEL and the 8-KPI dashboard."""

    def record(self, event: dict) -> None:
        raise NotImplementedError("FINALS")


class EnrichOrValueStoreRewardService(RewardService):
    """Needs: the Enrich Points hook, or IATA Value Store credit if the mentor
    confirms it is allowed (finding F4)."""

    def upgrade_reward(self, pnr: dict) -> dict | None:
        raise NotImplementedError("FINALS")
