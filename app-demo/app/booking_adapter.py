"""Booking adapter: turns what a visitor typed into the clues the middleware uses.

Everything after this step (filter, stock gate, ranker, timing) is the same code
that runs for the fixture passengers, so the rules behave identically.
"""

import hashlib
from datetime import date

from app.errors import BadRequest
from app.travel import TravelData


def classify_email(email: str, rules: dict) -> dict:
    """Decide if an email address looks like a work email or a personal one.

    Personal = a known personal provider (gmail.com ...) or a school/university
    suffix. Anything else is treated as a work email.
    """
    text = (email or "").strip().lower()
    local, _, domain = text.rpartition("@")
    if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        return {"valid": False, "email_type": None, "domain": None,
                "sentence": "Enter a full email address, for example name@company.com."}

    if domain in rules["personal_email_domains"]:
        return {"valid": True, "email_type": "personal", "domain": domain,
                "sentence": f"{domain} is a personal email provider, so this is treated as a personal email."}
    for suffix in rules["personal_email_suffixes"]:
        if domain.endswith(suffix):
            return {"valid": True, "email_type": "personal", "domain": domain,
                    "sentence": f"{domain} is a school or university address, so this is treated as a personal email."}
    return {"valid": True, "email_type": "company", "domain": domain,
            "sentence": f"{domain} is not a personal email provider, so this is treated as a work email."}


def _parse_date(value, field_label: str) -> date:
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise BadRequest(f"{field_label} must be a valid date.")


def booking_to_pnr(booking: dict, rules: dict, travel: TravelData, today: date,
                   require_email: bool = True) -> dict:
    """Build a PNR dict (the same shape as the fixture passengers) from the form.

    require_email: the email is needed for the work/personal segment on the extra
    services and after-booking pages. The flight-page pop-up, fare freeze and
    travel insurance do not need it (the email is only entered later), so they
    pass require_email=False and a missing email is treated as personal.
    """
    origin = str(booking.get("origin", "")).upper()
    destination = str(booking.get("destination", "")).upper()
    travel.airport(origin)
    travel.airport(destination)
    if origin == destination:
        raise BadRequest("Choose two different airports for From and To.")

    departure = _parse_date(booking.get("departure_date"), "Departure date")
    if departure < today:
        raise BadRequest("Departure date cannot be in the past.")
    if booking.get("return_date"):
        returning = _parse_date(booking["return_date"], "Return date")
        if returning < departure:
            raise BadRequest("Return date must be on or after the departure date.")

    adults = int(booking.get("adults", 1))
    children = int(booking.get("children", 0))
    infants = int(booking.get("infants", 0))
    if adults < 1:
        raise BadRequest("At least one adult must travel.")
    if infants > adults:
        raise BadRequest("Each infant must travel with an adult, so infants cannot outnumber adults.")
    if adults + children + infants > 9:
        raise BadRequest("A booking can have at most 9 travellers in this demo.")

    email = classify_email(booking.get("contact_email", ""), rules)
    if not email["valid"]:
        if require_email:
            raise BadRequest(email["sentence"])
        # Email not entered yet (flight page): treat as personal for now.
        email = {"valid": True, "email_type": "personal", "domain": None}

    fare = booking.get("fare") or "value"
    # M8 (illustrative): Business now opens into sub-fares like Economy does.
    valid_fares = ("value", "basic", "flex", "business", "business_saver", "business_flex")
    if fare not in valid_fares:
        raise BadRequest(f"Unknown fare '{fare}'. Choose Value, Basic, Flex, "
                         "Business Saver or Business Flex.")
    cabin = "business" if fare.startswith("business") else "economy"

    # Pick the chosen flight (or the first one that day).
    options = travel.search(origin, destination, departure, booking.get("layover_hours"))
    wanted = booking.get("flight_id")
    # Prefer the chosen flight. If it is not on this route (for example a stale id
    # carried from the other leg), fall back to the first option instead of failing:
    # the exact flight only affects the live stock check, not who the passenger is.
    chosen = next((o for o in options if o["flight_id"] == wanted), None) if wanted else options[0]
    if chosen is None:
        chosen = options[0]

    if children or infants:
        party = "family"
    elif adults == 1:
        party = "solo_adult"
    else:
        party = "adult_group"
    has_child = children > 0

    enrich_number = str(booking.get("enrich_number") or "").strip()
    holds = list(dict.fromkeys(list(booking.get("holds") or []) + rules["fare_includes"].get(fare, [])))
    key = f"{email['domain']}|{booking.get('contact_email', '').strip().lower()}|{departure.isoformat()}"
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()

    return {
        "pnr_id": "WEB-" + digest[:6].upper(),
        "passenger_id": "P-" + digest[6:14],
        "enrich_id": enrich_number,
        "route": f"{origin}-{destination}",
        "destination": destination,
        "flight_id": chosen["flight_id"],
        "seats_left": chosen.get("economy_seats_left"),
        "duration_hours": chosen["first_leg_hours"],
        "party": party,
        "has_infant": infants > 0,
        "has_child": has_child,
        "email_type": email["email_type"],
        "email_domain": email["domain"],
        "travel_days": "weekend" if departure.weekday() in rules["weekend_weekdays"] else "weekday",
        "cabin": cabin,
        "fare": fare,
        "connecting_at_klia": chosen["stops"] > 0,
        "layover_hours": chosen["layover_hours"],
        "booking_lead_days": (departure - today).days,
        "departure_date": departure.isoformat(),
        "holds": holds,
        "holds_insurance": bool(booking.get("holds_insurance")),
    }
