"""Demo flight search. All schedule and fare data is made up (fixtures/travel.json).

Every route goes through the Kuala Lumpur hub (KUL). A trip between two other
airports is a connection through KUL.
"""

import json
from datetime import date, datetime, timedelta
from pathlib import Path

from app.errors import BadRequest


def _clock(text: str) -> tuple[int, int]:
    hours, minutes = text.split(":")
    return int(hours), int(minutes)


def _duration_text(hours: float) -> str:
    total_minutes = round(hours * 60)
    return f"{total_minutes // 60}h {total_minutes % 60:02d}m"


class TravelData:
    def __init__(self, data: dict):
        self.hub = data["hub"]
        self.default_layover = data["layover_default_hours"]
        self.fare_steps = data["fare_steps"]
        # M8 (illustrative): Business sub-fares, mirroring the Economy families.
        self.business_steps = data.get("business_steps", {})
        self._airports = {a["code"]: a for a in data["airports"]}
        self._routes = data["routes"]

    @classmethod
    def from_file(cls, path: Path) -> "TravelData":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def airports(self) -> list[dict]:
        return list(self._airports.values())

    def airport(self, code: str) -> dict:
        if code not in self._airports:
            raise BadRequest(f"We do not fly to '{code}' in this demo. Pick an airport from the list.")
        return self._airports[code]

    # ---------------------------------------------------------------- one leg
    def _leg(self, origin: str, destination: str, flight_index: int, depart_day: date,
             depart_clock: tuple[int, int] | None = None) -> dict:
        """One flight between the hub and another airport."""
        other = destination if origin == self.hub else origin
        route = self._routes[other]
        flight = route["flights"][flight_index]
        if origin == self.hub:
            number, depart_text = flight["from_kul_id"], flight["from_kul_depart"]
        else:
            number, depart_text = flight["to_kul_id"], flight["to_kul_depart"]
        hours = route["hours"]
        h, m = depart_clock or _clock(depart_text)
        depart = datetime(depart_day.year, depart_day.month, depart_day.day, h, m)
        offset = self._airports[destination]["utc_offset"] - self._airports[origin]["utc_offset"]
        arrive = depart + timedelta(hours=hours + offset)
        return {
            "flight_no": number, "origin": origin, "destination": destination, "hours": hours,
            "depart_time": depart.strftime("%H:%M"), "arrive_time": arrive.strftime("%H:%M"),
            "arrive_day_offset": (arrive.date() - depart.date()).days,
            "_depart": depart, "_arrive": arrive,
        }

    def _fares(self, *route_keys: str) -> dict:
        economy = sum(self._routes[k]["economy_myr"] for k in route_keys)
        business = sum(self._routes[k]["business_myr"] for k in route_keys)
        # business stays a single number for anything that reads it directly;
        # business_fares breaks it into the illustrative sub-fares (M8).
        business_fares = {name: round(business + step, 2)
                          for name, step in self.business_steps.items()}
        return {
            "economy": {name: round(economy + step, 2) for name, step in self.fare_steps.items()},
            "business": round(business, 2),
            "business_fares": business_fares,
        }

    # ----------------------------------------------------------------- search
    def search(self, origin: str, destination: str, departure: date,
               layover_hours: float | None = None) -> list[dict]:
        origin, destination = origin.upper(), destination.upper()
        self.airport(origin)
        self.airport(destination)
        if origin == destination:
            raise BadRequest("Choose two different airports for From and To.")

        results: list[dict] = []
        if self.hub in (origin, destination):
            other = destination if origin == self.hub else origin
            for i, flight in enumerate(self._routes[other]["flights"]):
                leg = self._leg(origin, destination, i, departure)
                results.append(self._itinerary([leg], self._fares(other), flight["seats_left"], None))
        else:
            layover = float(layover_hours if layover_hours is not None else self.default_layover)
            for i, first in enumerate(self._routes[origin]["flights"]):
                leg1 = self._leg(origin, self.hub, i, departure)
                # The second flight leaves after the layover, at the same clock time each day.
                arrive_hub = leg1["_arrive"] + timedelta(hours=layover)
                leg2 = self._leg(self.hub, destination, 0, arrive_hub.date(),
                                 (arrive_hub.hour, arrive_hub.minute))
                results.append(self._itinerary([leg1, leg2], self._fares(origin, destination),
                                               first["seats_left"], layover))
                break  # one connecting option is enough for the demo
        results.sort(key=lambda r: r["depart_time"])
        return results

    def _itinerary(self, legs: list[dict], fares: dict, seats_left: int, layover: float | None) -> dict:
        first, last = legs[0], legs[-1]
        # Total time = flying time of every leg plus the layover (time zones do not change it).
        flying = sum(leg["hours"] for leg in legs) + (layover or 0)
        public_legs = [{k: v for k, v in leg.items() if not k.startswith("_")} for leg in legs]
        return {
            "flight_id": first["flight_no"],
            "flight_numbers": [leg["flight_no"] for leg in legs],
            "origin": first["origin"], "destination": last["destination"],
            "depart_time": first["depart_time"], "arrive_time": last["arrive_time"],
            "arrive_day_offset": (last["_arrive"].date() - first["_depart"].date()).days,
            "first_leg_hours": first["hours"],
            "duration_hours": round(flying, 2), "duration_text": _duration_text(flying),
            "stops": len(legs) - 1, "via": self.hub if len(legs) > 1 else None,
            "layover_hours": layover, "legs": public_legs,
            "economy_seats_left": seats_left, "fares": fares,
        }
