"""HTTP API. Start it with run.cmd, then open http://127.0.0.1:8000

    POST /decide          the main call: a booking (form) or booking reference, a channel, a trip stage
    POST /events          record viewed / clicked / dismissed / bought ...
    POST /detect-email    does this email look like a work email?
    POST /travel/search   flights and fares for the demo booking pages
    GET  /travel/airports airports for the search form
    GET  /demo-travellers presets that fill the booking form
    GET  /scenarios       the fixture passengers used by the side-by-side view
    GET  /stages          the trip stages with their plain-language labels
    POST /reset           demo only: clear the reminder limit and dismissals
    GET  /                the landing page; the pages live under /ui
"""

from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.booking_adapter import classify_email
from app.errors import BadRequest, UnknownPnr
from app.wiring import BASE_DIR, build_engine, load_json


class DecideRequest(BaseModel):
    pnr_id: str | None = None             # a fixture passenger, or...
    booking: dict | None = None           # ...the form a visitor filled in
    channel: str = "web"
    stage: str = "booking"
    stock_override: dict[str, int] = {}   # demo only: {"extra_legroom": 0}
    force_group: str | None = None        # demo only: "treatment" or "control"
    preview: bool = False                 # demo only: do not count as a sent reminder


class EventRequest(BaseModel):
    pnr_id: str
    offer_id: str
    type: str
    decision_id: str | None = None
    stage: str | None = None


class EmailRequest(BaseModel):
    email: str = ""


class SearchRequest(BaseModel):
    origin: str
    destination: str
    departure_date: str
    layover_hours: float | None = None


class PopupRequest(BaseModel):
    booking: dict
    leg: str = "departing"          # "departing" or "returning"
    chosen_fare: str = "value"
    seen_before: list[str] = []     # legs where the pop-up was already shown
    dismissed: bool = False


class InsuranceRequest(BaseModel):
    booking: dict
    holds_insurance: bool = False


class FareFreezeRequest(BaseModel):
    booking: dict


def create_app(events_path: Path | None = None, base_dir: Path = BASE_DIR) -> FastAPI:
    engine, pnr_source = build_engine(events_path, base_dir)
    app = FastAPI(title="MH SmartOffer MVP (illustrative, mock data)")
    travellers = load_json(base_dir / "fixtures" / "demo_travellers.json")["travellers"]

    def readable_errors(call):
        try:
            return call()
        except UnknownPnr as err:
            raise HTTPException(status_code=404, detail=f"Unknown booking reference '{err}'")
        except ValueError as err:  # BadRequest and fixture problems (missing field)
            raise HTTPException(status_code=422, detail=str(err))

    @app.post("/decide")
    def decide(req: DecideRequest) -> dict:
        return readable_errors(lambda: engine.decide(
            req.pnr_id, req.channel, req.stage, req.stock_override, req.force_group,
            booking=req.booking, preview=req.preview))

    @app.post("/events")
    def events(req: EventRequest) -> dict:
        readable_errors(lambda: engine.record_event(req.pnr_id, req.offer_id, req.type, req.decision_id, req.stage))
        return {"ok": True}

    @app.post("/detect-email")
    def detect_email(req: EmailRequest) -> dict:
        return classify_email(req.email, engine.rules)

    @app.get("/travel/airports")
    def airports() -> list[dict]:
        return engine.travel.airports()

    @app.post("/travel/search")
    def search(req: SearchRequest) -> list[dict]:
        def run():
            try:
                departure = date.fromisoformat(req.departure_date)
            except ValueError:
                raise BadRequest("Departure date must be a valid date.")
            return engine.travel.search(req.origin, req.destination, departure, req.layover_hours)
        return readable_errors(run)

    @app.get("/demo-travellers")
    def demo_travellers() -> list[dict]:
        return travellers

    @app.post("/flight-popup")
    def flight_popup(req: PopupRequest) -> dict:
        return readable_errors(lambda: engine.flight_popup(
            req.booking, req.leg, req.chosen_fare, req.seen_before, req.dismissed))

    @app.post("/travel-insurance")
    def travel_insurance(req: InsuranceRequest) -> dict:
        return readable_errors(lambda: engine.travel_insurance(req.booking, req.holds_insurance))

    @app.post("/fare-freeze")
    def fare_freeze(req: FareFreezeRequest) -> dict:
        return readable_errors(lambda: engine.fare_freeze(req.booking))

    @app.get("/scenarios")
    def scenarios() -> list[dict]:
        return pnr_source.list_scenarios()

    @app.get("/stages")
    def stages() -> list[dict]:
        return engine.rules["stages"]

    @app.get("/demo-economics")
    def demo_economics() -> dict:
        # Illustrative attach-rate assumptions used only for the counterfactual
        # revenue tally in the compare view. Not a forecast (see rules.json note).
        return engine.rules["demo_economics"]

    @app.post("/reset")
    def reset() -> dict:
        engine.state.reset()
        return {"ok": True}

    ui_dir = base_dir / "ui"
    app.mount("/ui", StaticFiles(directory=ui_dir, html=True), name="ui")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> Response:
        return Response(status_code=204)

    @app.get("/")
    def home() -> FileResponse:
        return FileResponse(ui_dir / "index.html")

    return app


app = create_app()
