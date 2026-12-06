"""Rule-based Ranker (Right Product). The MVP version of the Ranker port.

It does NOT decide how many offers to show or when. It only gives each offer a
score from the table in config/rules.json (ranking[segment][stage][offer]).
FINALS: replace this class with a trained model behind the same interface.
"""

from ports.interfaces import Ranker


class RuleRanker(Ranker):
    def __init__(self, rules: dict):
        self._rules = rules

    def _weights(self, segment: str, stage: str) -> dict:
        """Scores for one segment at one stage. {} means 'stay quiet on purpose'."""
        table = self._rules["ranking"]
        if segment in table and stage in table[segment]:
            return table[segment][stage]
        return table.get("*", {}).get(stage, {})

    def rank(self, context: dict, candidates: list[dict]) -> list[dict]:
        # context["score_sources"] is set by the Timing Engine. Normally it is
        # just the current stage. For late bookers it also pulls in some offers
        # from later stages (see timing.py).
        features = context.get("features", [])
        is_group = "adult_group" in features
        group_offers = self._rules.get("group_offers", {}) if is_group else {}

        scores: dict[str, float] = {}
        group_scored: set[str] = set()
        for source in context["score_sources"]:
            weights = dict(self._weights(context["segment"], source["stage"]))
            # M16: a group of adults also sees group offers for this stage.
            for offer_id, weight in group_offers.get(source["stage"], {}).items():
                if weights.get(offer_id, 0.0) < weight:
                    group_scored.add(offer_id)
                weights[offer_id] = max(weights.get(offer_id, 0.0), weight)
            for offer_id, weight in weights.items():
                if source["only"] is not None and offer_id not in source["only"]:
                    continue
                scores[offer_id] = max(scores.get(offer_id, 0.0), weight)

        results = []
        for offer in candidates:
            offer_id = offer["id"]
            if offer_id not in scores or offer.get("included"):
                continue  # not relevant here, or an included item (never an upsell)
            score = scores[offer_id]
            if offer_id in context.get("past_purchases", []):
                score += self._rules["history_boost"]
            results.append({
                "offer_id": offer_id,
                "score": round(min(score, 1.0), 2),
                "reason": self._reason(context["segment"], offer_id, offer_id in group_scored),
                "bundle": offer["bundle"],
            })
        results.sort(key=lambda r: (-r["score"], r["offer_id"]))
        return results

    def _reason(self, segment: str, offer_id: str, is_group: bool = False) -> str:
        reasons = self._rules["reasons"]
        if is_group and f"group.{offer_id}" in reasons:
            return reasons[f"group.{offer_id}"]
        return (reasons.get(f"{segment}.{offer_id}")
                or reasons.get(f"default.{offer_id}")
                or reasons["fallback"])
