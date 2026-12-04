"""Timing Engine (Dynamic Timing).

Decides: is this stage active for this passenger, which stages' scores should
be used, and how many hero cards to show. The frequency cap lives in state.py.
"""


def get_stage(rules: dict, stage_id: str) -> dict | None:
    for stage in rules["stages"]:
        if stage["id"] == stage_id:
            return stage
    return None


def check_stage(ctx: dict, stage: dict) -> tuple[bool, str | None]:
    """Return (applicable, reason_if_not)."""
    only_if = stage.get("only_if")
    if only_if == "early_booker" and not ctx["early_booker"]:
        return False, "This reminder is only for early bookers (passengers who booked months ahead)."
    if only_if == "connecting_klia" and not ctx["connecting_klia"]:
        return False, "This only applies to passengers changing planes at KLIA (Kuala Lumpur International Airport)."
    if stage.get("skip_if") == "late_booker" and ctx["late_booker"]:
        return False, "This passenger booked under 48 hours before departure, so the 3-days-before reminder is skipped."
    return True, None


def score_sources(ctx: dict, stage_id: str, rules: dict) -> list[dict]:
    """Which stage tables the ranker should read.

    A late booker (under 48h) at 'booking' also gets the lounge and upgrade
    offers from the T-72h and T-24h tables right away.
    """
    sources: list[dict] = [{"stage": stage_id, "only": None}]
    if ctx["late_booker"] and stage_id == "booking":
        pull = rules["late_booker_pull_forward"]
        for from_stage in pull["from_stages"]:
            sources.append({"stage": from_stage, "only": pull["offers"]})
    return sources


def pick_hero(ranked: list[dict], rules: dict) -> list[dict]:
    """Top 1-2 offers that score at least hero_min_score."""
    strong = [r for r in ranked if r["score"] >= rules["hero_min_score"]]
    return strong[: rules["hero_max"]]
