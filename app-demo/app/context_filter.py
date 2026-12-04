"""Context Filter (Right People).

Turns a booking + profile into a flat "context" dict, picks the passenger's
segment (S1..S5), and applies the suppression rules from config/rules.json.
"""


def build_context(pnr: dict, profile: dict, rules: dict) -> dict:
    """Combine PNR clues and profile into one dict the other steps read."""
    flight_length = "short" if pnr["duration_hours"] <= rules["short_flight_max_hours"] else "long"
    lead_days = pnr["booking_lead_days"]
    ctx = {
        "pnr_id": pnr["pnr_id"],
        "party": pnr["party"],
        "has_infant": pnr["has_infant"],
        "email_type": pnr["email_type"],
        "travel_days": pnr["travel_days"],
        "cabin": pnr["cabin"],
        "connecting_klia": pnr["connecting_at_klia"],
        "flight_length": flight_length,
        "booking_lead_days": lead_days,
        "early_booker": lead_days >= rules["early_booker_min_days"],
        "late_booker": lead_days < rules["late_booker_max_days"],
        "enrich_tier": profile["enrich_tier"],
        "past_purchases": profile.get("past_purchases", []),
    }
    ctx["segment"] = pick_segment(ctx)
    return ctx


def pick_segment(ctx: dict) -> str:
    """Segments match the five rows in the Power BI dashboard.

    S1 Short / Work      S2 Short / Weekend shopper     S3 Long / Work
    S4 Long / Family     S5 KLIA transit
    """
    if ctx["connecting_klia"]:
        return "S5"
    if ctx["flight_length"] == "long":
        return "S4" if ctx["party"] == "family" else "S3"
    # short flight: work if company email or a weekday trip, otherwise weekend shopper
    if ctx["email_type"] == "company" or ctx["travel_days"] == "weekday":
        return "S1"
    return "S2"


def _matches(condition: dict, ctx: dict) -> bool:
    """True if every field in the condition matches. A list means 'any of these'."""
    for field, expected in condition.items():
        actual = ctx.get(field)
        if isinstance(expected, list):
            if actual not in expected:
                return False
        elif actual != expected:
            return False
    return True


def _rule_applies(rule: dict, ctx: dict) -> bool:
    if "when" in rule:
        return _matches(rule["when"], ctx)
    return any(_matches(c, ctx) for c in rule.get("when_any", []))


def apply_suppression(ctx: dict, pnr: dict, rules: dict) -> tuple[dict, list[dict]]:
    """Return (removed, log).

    removed: {offer_id: rule_id} for every offer that must not be shown.
    log: one entry per removed offer, so the demo can explain why.
    """
    removed: dict[str, str] = {}
    log: list[dict] = []

    for rule in rules["suppression_rules"]:
        if _rule_applies(rule, ctx):
            for offer_id in rule["remove"]:
                if offer_id not in removed:
                    removed[offer_id] = rule["id"]
                    log.append({"offer_id": offer_id, "rule": rule["id"], "label": rule["label"]})

    # Rule 4: the passenger already holds it, so there is nothing to sell.
    # A held bundle also covers the offers inside it (rules.json: held_implies).
    implied = rules.get("held_implies", {})
    for held in pnr.get("holds", []):
        for offer_id in [held] + [o for o in implied.get(held, []) if o != held]:
            if offer_id not in removed:
                removed[offer_id] = "already_held"
                label = ("Passenger already holds this add-on" if offer_id == held
                         else "Already included in a bundle the passenger holds")
                log.append({"offer_id": offer_id, "rule": "already_held", "label": label})

    return removed, log
