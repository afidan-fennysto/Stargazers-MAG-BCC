"""Three middleware decisions that happen outside the extra-services list:

  - the flight-page upgrade pop-up (show it, or stay out of the way?)
  - the payment-page travel insurance (new customer, or likely already covered?)
  - the fare-freeze toggle (useful hold, or pointless this close to the trip?)

Each one is a plain function that takes the booking context and returns a small
dict the page can render, plus a plain-language reason. All thresholds live in
config/rules.json, so the mentor can change them without touching code.
"""


def _offer(offers_by_id: dict, offer_id: str) -> dict:
    return offers_by_id.get(offer_id, {})


def flight_popup(ctx: dict, chosen_fare: str, leg: str, seen_before: list[str],
                 dismissed: bool, rules: dict, offers_by_id: dict) -> dict:
    """Decide whether to show the 'Upgrade to Economy Flex' pop-up on a flight page.

    leg is 'departing' or 'returning'. seen_before is the list of legs where the
    pop-up was already shown this booking. The middleware never shows the same
    deal twice and never shows it when it is pointless.
    """
    cfg = rules["flight_popup"]
    base = {"offer_id": cfg["offer_id"], "title": cfg["title"], "subtitle": cfg["subtitle"],
            "benefits": cfg["benefits"], "upgrade_price_myr": cfg["upgrade_price_myr"],
            "image": _offer(offers_by_id, cfg["offer_id"]).get("image")}

    if dismissed:
        return {**base, "show": False, "reason": cfg["skip_reasons"]["already_dismissed"]}
    if chosen_fare not in cfg["upgrade_from"]:
        return {**base, "show": False, "reason": cfg["skip_reasons"]["already_flex"]}
    if seen_before:
        return {**base, "show": False, "reason": cfg["skip_reasons"]["already_shown"]}
    return {**base, "show": True,
            "reason": "A cheaper cabin was chosen and this upgrade has not been offered yet, "
                      "so the pop-up is worth showing once."}


def travel_insurance(ctx: dict, holds_insurance: bool, rules: dict, offers_by_id: dict) -> dict:
    """Decide whether to offer travel insurance on the payment page."""
    cfg = rules["travel_insurance"]
    offer = _offer(offers_by_id, cfg["offer_id"])
    base = {"offer_id": cfg["offer_id"], "title": offer.get("title"),
            "description": offer.get("description"),
            "per_passenger_per_day_myr": cfg["per_passenger_per_day_myr"]}
    tier = ctx.get("enrich_tier", "none")

    if holds_insurance and cfg.get("skip_if_holds_insurance"):
        return {**base, "show": False, "reason": cfg["skip_reason_holds"]}
    if tier in cfg["skip_tiers"]:
        return {**base, "show": False, "reason": cfg["skip_reason_tier"].format(tier=tier.title())}
    return {**base, "show": True, "reason": cfg["show_reason"]}


def fare_freeze(ctx: dict, rules: dict, offers_by_id: dict) -> dict:
    """Decide whether to offer Fare Freeze on the extra-services page."""
    cfg = rules["fare_freeze"]
    offer = _offer(offers_by_id, cfg["offer_id"])
    base = {"offer_id": cfg["offer_id"], "title": offer.get("title"),
            "description": offer.get("description"), "hold_hours": cfg["hold_hours"],
            "price_pct_of_fare": cfg["price_pct_of_fare"]}
    lead = ctx.get("booking_lead_days", 0)
    fare = ctx.get("fare")

    if lead < cfg["min_lead_days"]:
        return {**base, "show": False, "reason": cfg["skip_reason_soon"].format(days=cfg["min_lead_days"])}
    # M9: Fare Freeze should not appear on every booking. Show it only for the
    # changeable/undecided fares where holding the price is worth it.
    show_fares = cfg.get("show_fares")
    if show_fares is not None and fare is not None and fare not in show_fares:
        return {**base, "show": False, "reason": cfg["skip_reason_fare"]}
    return {**base, "show": True, "reason": cfg["show_reason"].format(hours=cfg["hold_hours"])}
