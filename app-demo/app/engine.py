"""The decision pipeline. Read decide() from top to bottom: it is the whole idea.

    1. read booking + profile        (ports, or the booking form via booking_adapter)
    2. assign Treatment or Control   (ExperimentAssigner)
    3. build context + segment       (context_filter)
    4. hide awkward offers           (context_filter)
    5. remove sold-out offers        (stock_gate)
    6. rank                          (ranker)
    7. timing: is this point in the trip active, how many picks, reminder limit   (timing, state)
    8. build the response: recommended picks + the rest + plain explanations
"""

from datetime import date
from typing import Callable

from app import moments, timing
from app.booking_adapter import booking_to_pnr
from app.context_filter import apply_suppression, build_context
from app.errors import BadRequest, UnknownPnr
from app.explain import context_summary, context_summary_light, explain
from app.state import SessionState
from app.stock_gate import apply_stock_gate
from app.travel import TravelData
from ports.interfaces import (
    EventSink,
    ExperimentAssigner,
    InventoryProvider,
    PnrProvider,
    ProfileProvider,
    Ranker,
    RewardService,
)

EVENT_TYPES = {"viewed", "clicked", "drawer_opened", "dismissed", "bought", "refunded"}
GROUPS = {"treatment", "control"}

__all__ = ["Engine", "BadRequest", "UnknownPnr", "EVENT_TYPES"]


class Engine:
    def __init__(self, *, rules: dict, offers: list[dict], pnrs: PnrProvider,
                 inventory: InventoryProvider, profiles: ProfileProvider, ranker: Ranker,
                 assigner: ExperimentAssigner, sink: EventSink, reward: RewardService,
                 travel: TravelData | None = None, clock: Callable[[], date] = date.today):
        self.rules = rules
        self.offers = offers
        self.offers_by_id = {o["id"]: o for o in offers}
        self.pnrs = pnrs
        self.inventory = inventory
        self.profiles = profiles
        self.ranker = ranker
        self.assigner = assigner
        self.sink = sink
        self.reward = reward
        self.travel = travel
        self.clock = clock
        self.state = SessionState()
        self._counter = 0

    # ------------------------------------------------------------------ decide
    def decide(self, pnr_id: str | None = None, channel: str = "web", stage: str = "booking",
               stock_override: dict | None = None, force_group: str | None = None,
               booking: dict | None = None, preview: bool = False) -> dict:
        """Decide what to show.

        Give either pnr_id (a fixture passenger) or booking (the form a visitor filled in).
        preview=True answers "what would be shown" without counting it as a sent reminder.
        """
        stock_override = stock_override or {}
        self._validate(channel, stage, force_group)

        pnr, ctx = self._resolve(pnr_id, booking)
        group = force_group or self.assigner.assign(pnr["passenger_id"])
        self._counter += 1
        decision_id = f"d-{self._counter:04d}"

        if group == "control":
            response = self._control_response(decision_id, ctx, channel, stage)
        else:
            response = self._treatment_response(decision_id, pnr, ctx, channel, stage, stock_override, preview)

        segment_name = self.rules["segment_names"][ctx["segment"]]
        response.update({
            "pnr_id": pnr["pnr_id"],
            "segment_name": segment_name,
            "stage_label": timing.get_stage(self.rules, stage)["label"],
            "context": context_summary(ctx, pnr),
            "features": self.rules.get("feature_names") and [
                self.rules["feature_names"].get(f, f) for f in ctx.get("features", [])
            ] or [],
            "explanations": explain(ctx, pnr, segment_name, self.rules),
        })

        if not preview:
            self.sink.record({
                "type": "decision", "decision_id": decision_id, "pnr_id": pnr["pnr_id"], "group": group,
                "stage": stage, "channel": channel, "quiet": response["quiet"],
                "hero": [h["offer_id"] for h in response["hero"]],
            })
        return response

    def _resolve(self, pnr_id: str | None, booking: dict | None,
                 require_email: bool = True) -> tuple[dict, dict]:
        """Build (pnr, context) from either a fixture passenger or a booking form."""
        if booking is not None:
            if self.travel is None:
                raise BadRequest("Booking forms are not available in this setup.")
            pnr = booking_to_pnr(booking, self.rules, self.travel, self.clock(), require_email=require_email)
            profile = dict(self.profiles.get_profile(pnr["enrich_id"]))
            tier = booking.get("enrich_tier")
            if tier:
                if tier not in self.rules["enrich_tiers"]:
                    raise BadRequest(f"Unknown Enrich tier '{tier}'.")
                profile["enrich_tier"] = tier
        else:
            if not pnr_id:
                raise BadRequest("Send either a booking reference or a booking form.")
            try:
                pnr = self.pnrs.get_pnr(pnr_id)
            except KeyError:
                raise UnknownPnr(pnr_id)
            profile = self.profiles.get_profile(pnr["enrich_id"])
        return pnr, build_context(pnr, profile, self.rules)

    # ------------------------------------------- moment decisions (demo pages)
    def flight_popup(self, booking: dict, leg: str, chosen_fare: str,
                     seen_before: list[str] | None = None, dismissed: bool = False) -> dict:
        """The 'Upgrade to Economy Flex' pop-up decision for a flight page."""
        _, ctx = self._resolve(None, booking, require_email=False)
        result = moments.flight_popup(ctx, chosen_fare, leg, seen_before or [], dismissed,
                                      self.rules, self.offers_by_id)
        result["context"] = context_summary_light(ctx)
        return result

    def travel_insurance(self, booking: dict, holds_insurance: bool = False) -> dict:
        """The payment-page travel insurance decision."""
        pnr, ctx = self._resolve(None, booking, require_email=False)
        holds = holds_insurance or bool(pnr.get("holds_insurance"))
        result = moments.travel_insurance(ctx, holds, self.rules, self.offers_by_id)
        result["context"] = context_summary_light(ctx)
        return result

    def fare_freeze(self, booking: dict) -> dict:
        """The extra-services Fare Freeze decision."""
        _, ctx = self._resolve(None, booking, require_email=False)
        result = moments.fare_freeze(ctx, self.rules, self.offers_by_id)
        result["context"] = context_summary_light(ctx)
        return result

    def _validate(self, channel: str, stage: str, force_group: str | None) -> None:
        channels = self.rules["push_channels"] + self.rules["pull_channels"]
        if channel not in channels:
            raise BadRequest(f"Unknown channel '{channel}'. Use one of {channels}.")
        if timing.get_stage(self.rules, stage) is None:
            ids = [s["id"] for s in self.rules["stages"]]
            raise BadRequest(f"Unknown stage '{stage}'. Use one of {ids}.")
        if force_group is not None and force_group not in GROUPS:
            raise BadRequest(f"force_group must be one of {sorted(GROUPS)}.")

    # ----------------------------------------------------------------- control
    def _control_response(self, decision_id: str, ctx: dict, channel: str, stage: str) -> dict:
        """Control group = today's static checkout: every card, fixed order, no ranking."""
        is_push = channel in self.rules["push_channels"]
        static = sorted((o for o in self.offers if o["source"] == "checkout_screenshot"),
                        key=lambda o: o["static_order"])
        return {
            "decision_id": decision_id, "group": "control", "segment": ctx["segment"],
            "stage": stage, "channel": channel,
            "quiet": is_push,
            "quiet_reason": ("Current checkout: the existing experience sends no personalised email."
                             if is_push else None),
            "soft": False,
            "hero": [],
            "drawer": [] if is_push else [self._card(o) for o in static],
            "suppressed": [], "removed_by_stock": [], "sold_out_items": [], "upgrade_reward": None,
            "stage_applies": True,
        }

    # --------------------------------------------------------------- treatment
    def _treatment_response(self, decision_id: str, pnr: dict, ctx: dict, channel: str,
                            stage_id: str, stock_override: dict, preview: bool) -> dict:
        rules = self.rules
        stage = timing.get_stage(rules, stage_id)
        is_push = channel in rules["push_channels"]
        pnr_id = pnr["pnr_id"]

        # Step 4: hide awkward offers (Right People)
        removed, suppressed_log = apply_suppression(ctx, pnr, rules)
        for entry in suppressed_log:
            entry["title"] = self.offers_by_id[entry["offer_id"]]["title"]
        candidates = [o for o in self.offers if o["id"] not in removed]

        # Step 5: remove sold-out offers before ranking (Right Product)
        in_stock, sold_out = apply_stock_gate(candidates, pnr["flight_id"], self.inventory, stock_override)

        # Step 6: rank (Right Product)
        ctx["score_sources"] = timing.score_sources(ctx, stage_id, rules)
        ranked_all = self.ranker.rank(ctx, self.offers)          # before any filter
        ranked_no_gate = self.ranker.rank(ctx, candidates)       # before removing sold-out offers
        ranked = self.ranker.rank(ctx, in_stock)                 # after everything

        # Step 7: timing (Dynamic Timing)
        applicable, not_applicable_reason = timing.check_stage(ctx, stage)
        hero_scored: list[dict] = []
        hero_without_gate: set[str] = set()
        if applicable:
            not_dismissed = lambda rs: [r for r in rs if not self.state.is_dismissed(pnr_id, r["offer_id"])]
            hero_scored = timing.pick_hero(not_dismissed(ranked), rules)
            hero_without_gate = {r["offer_id"] for r in timing.pick_hero(not_dismissed(ranked_no_gate), rules)}

        quiet_reason = None
        soft = False
        if not applicable:
            quiet_reason = not_applicable_reason
        elif not hero_scored:
            if not ranked_all:
                quiet_reason = ("Nothing fits this passenger at this point in the trip, "
                                "so MH SmartOffer deliberately holds back.")
            else:
                quiet_reason = ("Every relevant offer is already held, sold out, dismissed, "
                                "or not relevant enough to recommend.")
            # M5/M10 soft fallback: the stage DOES apply but nothing scored high
            # enough to push. Rather than look broken in a live demo, offer one
            # gentle, clearly-labelled "available, not a priority" suggestion
            # derived from the passenger's features. A soft card is never a
            # pushed hero: it is suppressed on push channels and does not count
            # toward the reminder limit.
            soft_card = self._soft_fallback(ctx, in_stock)
            if soft_card is not None and not is_push:
                hero_scored = [soft_card]
                soft = True
                quiet_reason = None

        # Anti-spam: the reminder limit applies to push channels only, and never to a preview
        if is_push and hero_scored and not preview:
            cap = rules["frequency_cap_per_stage"]
            if self.state.can_send(pnr_id, stage_id, cap):
                self.state.mark_sent(pnr_id, stage_id)
            else:
                hero_scored = []
                quiet_reason = (f"Reminder limit reached: no more than {cap} reminders "
                                "for this point in the trip.")

        hero = [self._hero_card(r, hero_without_gate) for r in hero_scored]
        hero_ids = {h["offer_id"] for h in hero}

        # Pull channels keep everything else in the full list ("Prioritise, don't delete")
        drawer: list[dict] = []
        if not is_push:
            drawer = [self._card(o) for o in in_stock if o["drawer"] and o["id"] not in hero_ids]

        reward = None
        if "mhupgrade" in hero_ids:
            reward = self.reward.upgrade_reward(pnr)

        return {
            "decision_id": decision_id, "group": "treatment", "segment": ctx["segment"],
            "stage": stage_id, "channel": channel,
            "quiet": not hero, "quiet_reason": quiet_reason,
            "soft": soft,
            "hero": hero, "drawer": drawer,
            "suppressed": suppressed_log,
            "removed_by_stock": [o["id"] for o in sold_out],
            "sold_out_items": [{"offer_id": o["id"], "title": o["title"]} for o in sold_out],
            "upgrade_reward": reward,
            "stage_applies": applicable,
        }

    def _soft_fallback(self, ctx: dict, in_stock: list[dict]) -> dict | None:
        """One gentle, clearly-labelled suggestion when nothing scored as a hero (M5).

        Picks an offer by the passenger's features, from config. Returns a
        scored-card dict shaped like the ranker's output, flagged soft, or None
        if the fallback is disabled or the chosen offer is not available.
        """
        cfg = self.rules.get("soft_fallback", {})
        if not cfg.get("enabled"):
            return None
        available = {o["id"] for o in in_stock if not o.get("included") and o["drawer"]}
        by_feature = cfg.get("by_feature", {})
        offer_id = None
        for feature in ctx.get("features", []):
            candidate = by_feature.get(feature)
            if candidate and candidate in available:
                offer_id = candidate
                break
        if offer_id is None:
            default = cfg.get("default_offer")
            offer_id = default if default in available else None
        if offer_id is None:
            return None
        return {"offer_id": offer_id, "score": 0.0, "reason": cfg["reason"],
                "bundle": self.offers_by_id[offer_id]["bundle"], "soft": True}

    # ------------------------------------------------------------------ cards
    def _card(self, offer: dict) -> dict:
        return {
            "offer_id": offer["id"], "title": offer["title"], "description": offer["description"],
            "from_myr": offer["from_myr"], "price_note": offer["price_note"],
            "included": offer["included"], "bundle": offer["bundle"],
            "image": offer.get("image"),
        }

    def _hero_card(self, scored: dict, hero_without_gate: set[str]) -> dict:
        offer = self.offers_by_id[scored["offer_id"]]
        card = self._card(offer)
        card["reason"] = scored["reason"]
        card["score"] = scored["score"]
        card["soft"] = scored.get("soft", False)
        card["soft_label"] = self.rules.get("soft_fallback", {}).get("label") if scored.get("soft") else None
        card["promoted_after_stock_gate"] = scored["offer_id"] not in hero_without_gate
        card["discount_pct"] = None
        card["offer_price_myr"] = None
        if offer["bundle"] and offer["from_myr"] is not None:
            pct = self.rules["bundle_discount_pct"]
            card["discount_pct"] = pct
            card["offer_price_myr"] = round(offer["from_myr"] * (100 - pct) / 100, 2)
        return card

    # ----------------------------------------------------------------- events
    def record_event(self, pnr_id: str, offer_id: str, event_type: str,
                     decision_id: str | None = None, stage: str | None = None) -> None:
        if event_type not in EVENT_TYPES:
            raise BadRequest(f"Unknown event type '{event_type}'. Use one of {sorted(EVENT_TYPES)}.")
        if offer_id not in self.offers_by_id:
            raise BadRequest(f"Unknown offer '{offer_id}'.")
        if event_type == "dismissed":
            self.state.dismiss(pnr_id, offer_id)
        self.sink.record({"type": event_type, "pnr_id": pnr_id, "offer_id": offer_id,
                          "decision_id": decision_id, "stage": stage})
