"""Context Filter (Right People).

Turns a booking + profile into a flat "context" dict, describes the passenger
as a set of FEATURES (tags) they can hold several of (M4/M15), derives the
reporting segment (S1..S5) from those features, and applies the suppression
rules from config/rules.json.

A customer is a checklist of plain facts, not a single box. The five segments
stay as the outward reporting labels for the dashboard, but they are now
computed FROM the feature set, which is what lets the demo say
"shown because: work email + short flight".
"""


def build_context(pnr: dict, profile: dict, rules: dict) -> dict:
    """Combine PNR clues and profile into one dict the other steps read."""
    flight_length = "short" if pnr["duration_hours"] <= rules["short_flight_max_hours"] else "long"
    lead_days = pnr["booking_lead_days"]
    # has_child: known from the form (booking_adapter); for fixtures without the
    # field, treat any family booking as having a child for the demo.
    has_child = pnr.get("has_child", pnr["party"] == "family")
    seats_left = pnr.get("seats_left")
    full_flight = (seats_left is not None
                   and seats_left <= rules.get("fulfilment", {}).get("full_flight_seats_left_max", 0))
    ctx = {
        "pnr_id": pnr["pnr_id"],
        "party": pnr["party"],
        "has_infant": pnr["has_infant"],
        "has_child": has_child,
        "email_type": pnr["email_type"],
        "travel_days": pnr["travel_days"],
        "cabin": pnr["cabin"],
        "fare": pnr.get("fare"),
        "connecting_klia": pnr["connecting_at_klia"],
        "flight_length": flight_length,
        "booking_lead_days": lead_days,
        "early_booker": lead_days >= rules["early_booker_min_days"],
        "late_booker": lead_days < rules["late_booker_max_days"],
        "enrich_tier": profile["enrich_tier"],
        "past_purchases": profile.get("past_purchases", []),
        "destination": pnr.get("destination") or _destination_from_route(pnr.get("route")),
        "seats_left": seats_left,
        "full_flight": full_flight,
    }
    ctx["features"] = derive_features(ctx)
    ctx["segment"] = pick_segment(ctx)
    return ctx


def _destination_from_route(route: str | None) -> str | None:
    """'KUL-NRT' -> 'NRT'; 'SYD-KUL-BKI' -> 'BKI'. Used for partner-destination checks."""
    if not route:
        return None
    return route.split("-")[-1]


def derive_features(ctx: dict) -> list[str]:
    """M4/M15: describe the customer as a set of plain feature tags.

    A customer can hold several of these at once. The segment (S1..S5) is then
    derived from the features, not from a single hand-coded branch.
    """
    f: list[str] = []
    if ctx["enrich_tier"] != "none":
        f.append("enrich_member")
    f.append("work_email" if ctx["email_type"] == "company" else "personal_email")
    if ctx["party"] == "family":
        f.append("family")
    if ctx["party"] == "solo_adult":
        f.append("solo_adult")
    if ctx["party"] == "adult_group":
        f.append("adult_group")
    if ctx["has_infant"]:
        f.append("has_infant")
    if ctx["has_child"]:
        f.append("has_child")
    if ctx["early_booker"]:
        f.append("early_booker")
    if ctx["late_booker"]:
        f.append("late_booker")
    if ctx["connecting_klia"]:
        f.append("connecting_klia")
    f.append("short_flight" if ctx["flight_length"] == "short" else "long_flight")
    f.append("weekend_trip" if ctx["travel_days"] == "weekend" else "weekday_trip")
    if ctx["cabin"] == "business":
        f.append("business_cabin")
    if ctx.get("full_flight"):
        f.append("full_flight")
    return f


def pick_segment(ctx: dict) -> str:
    """Derive the reporting segment (S1..S5) FROM the feature set (M4/M15).

    The five segments still match the five rows in the Power BI dashboard, so
    the dashboard and the A/B story are unchanged. The only difference from the
    earlier design is that this now reads the feature tags instead of the raw
    fields, which keeps one source of truth for "who is this passenger".

    S1 Short / Work      S2 Short / Weekend shopper     S3 Long / Work
    S4 Long / Family     S5 KLIA transit
    """
    features = ctx.get("features") or derive_features(ctx)
    if "connecting_klia" in features:
        return "S5"
    if "long_flight" in features:
        return "S4" if "family" in features else "S3"
    # short flight: work if work email or a weekday trip, otherwise weekend shopper
    if "work_email" in features or "weekday_trip" in features:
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

    # Fulfilment rules (M16/M17): remove offers that cannot be fulfilled, and say so.
    fulfilment = rules.get("fulfilment", {})
    # (a) partner offers only where MAG has a ride/stay partner.
    partner_offers = fulfilment.get("partner_offers", [])
    partner_dests = fulfilment.get("partner_destinations", [])
    if partner_offers and ctx.get("destination") and ctx["destination"] not in partner_dests:
        for offer_id in partner_offers:
            if offer_id not in removed:
                removed[offer_id] = "no_partner_at_destination"
                log.append({"offer_id": offer_id, "rule": "no_partner_at_destination",
                            "label": fulfilment["partner_skip_label"]})
    # (b) seat/upgrade offers held back when the cabin is nearly full.
    if ctx.get("full_flight"):
        for offer_id in fulfilment.get("capacity_sensitive_offers", []):
            if offer_id not in removed:
                removed[offer_id] = "flight_nearly_full"
                log.append({"offer_id": offer_id, "rule": "flight_nearly_full",
                            "label": fulfilment["capacity_skip_label"]})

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
