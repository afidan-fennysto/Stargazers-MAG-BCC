"""Plain-language explanations for the demo panel.

Each sentence says what the middleware noticed and what that means. No codes.
"""


def context_summary(ctx: dict, pnr: dict) -> dict:
    """The detected facts as plain values (for the demo panel and for the report)."""
    return {
        "email_type": "work" if ctx["email_type"] == "company" else "personal",
        "email_domain": pnr.get("email_domain"),
        "flight_length": ctx["flight_length"],
        "flight_hours": pnr["duration_hours"],
        "travel_days": ctx["travel_days"],
        "party": ctx["party"],
        "has_infant": ctx["has_infant"],
        "has_child": ctx.get("has_child"),
        "cabin": ctx["cabin"],
        "enrich_tier": ctx["enrich_tier"],
        "connecting_klia": ctx["connecting_klia"],
        "days_before_departure": ctx["booking_lead_days"],
        "early_booker": ctx["early_booker"],
        "late_booker": ctx["late_booker"],
        "full_flight": ctx.get("full_flight"),
        "features": ctx.get("features", []),
    }


def feature_labels(ctx: dict, rules: dict) -> list[str]:
    """Plain-language labels for the passenger's features (M4/M15).

    Lets the demo say 'shown because: work email + short flight'.
    """
    names = rules.get("feature_names", {})
    return [names.get(f, f) for f in ctx.get("features", [])]


def context_summary_light(ctx: dict) -> dict:
    """A smaller summary for the pop-up, insurance and fare-freeze decisions."""
    return {
        "email_type": "work" if ctx["email_type"] == "company" else "personal",
        "enrich_tier": ctx["enrich_tier"],
        "days_before_departure": ctx["booking_lead_days"],
        "early_booker": ctx["early_booker"],
        "late_booker": ctx["late_booker"],
        "cabin": ctx["cabin"],
    }


def explain(ctx: dict, pnr: dict, segment_name: str, rules: dict | None = None) -> list[str]:
    lines: list[str] = []

    # Email
    domain = pnr.get("email_domain")
    if ctx["email_type"] == "company":
        who = f"The email address ({domain}) looks like a work email" if domain else "The booking uses a work email"
        lines.append(f"{who}, so holiday and tour promotions are hidden.")
    else:
        who = f"The email address ({domain}) is a personal email" if domain else "The booking uses a personal email"
        lines.append(f"{who}, so the trip is treated as leisure unless other clues say otherwise.")

    # Trip length and connection
    hours = pnr["duration_hours"]
    if ctx["connecting_klia"]:
        layover = pnr.get("layover_hours")
        wait = f" with about {layover:g} hours to wait" if layover else ""
        lines.append(f"The passenger changes planes at KLIA (Kuala Lumpur International Airport){wait}, "
                     "so transit offers such as a lounge pass apply.")
    elif ctx["flight_length"] == "short":
        lines.append(f"The flight takes about {hours:g} hours, so this is a short trip. "
                     "Long-haul extras such as 30kg baggage are not pushed.")
    else:
        lines.append(f"The flight takes about {hours:g} hours, so this is a long trip.")

    # Day of week
    day = "a weekend (Friday to Sunday)" if ctx["travel_days"] == "weekend" else "a weekday"
    lines.append(f"The trip starts on {day}.")

    # Who is travelling
    if ctx["party"] == "solo_adult":
        lines.append("One adult is travelling alone, so baby and infant options are hidden.")
    elif ctx["party"] == "family":
        extra = " including an infant" if ctx["has_infant"] else ""
        lines.append(f"Children or an infant are on the booking{extra}, so family offers such as seats together apply.")
    else:
        lines.append("Several adults are travelling together.")

    # Cabin and Enrich
    if ctx["cabin"] == "business":
        lines.append("The cabin is Business, which already includes lounge access, so lounge offers are hidden.")
    tier = ctx["enrich_tier"]
    if tier in ("gold", "platinum"):
        lines.append(f"The Enrich (frequent flyer) tier is {tier.title()}, which already includes lounge access, "
                     "so lounge offers are hidden.")
    elif tier == "none":
        lines.append("No Enrich (frequent flyer) tier is known for this passenger.")
    else:
        lines.append(f"The Enrich (frequent flyer) tier is {tier.title()}.")

    # Lead time
    days = ctx["booking_lead_days"]
    if ctx["early_booker"]:
        lines.append(f"The trip is booked {days} days ahead, so this passenger is an early booker "
                     "and also gets a gentle reminder 2 weeks before flying.")
    elif ctx["late_booker"]:
        lines.append(f"The trip is booked only {days} day(s) ahead, so reminders that would be too late are skipped "
                     "and lounge or upgrade offers come earlier.")
    else:
        lines.append(f"The trip is booked {days} days ahead.")

    if ctx.get("full_flight"):
        lines.append("This flight is nearly full, so seat and upgrade offers that might not be "
                     "fulfillable are held back.")

    lines.append(f"Passenger group: {segment_name}.")

    # M4/M15: show the features this passenger holds, so the demo can say
    # plainly why an offer was chosen ("shown because: work email + short flight").
    labels = feature_labels(ctx, rules) if rules is not None else None
    if labels:
        lines.append("This passenger is described by: " + ", ".join(labels) + ".")
    return lines
