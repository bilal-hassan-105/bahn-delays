"""HTTP API for the web UI.

Run: uvicorn bahn_delays.api:create_app --factory
"""

from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from bahn_delays.explain import explain
from bahn_delays.history import History
from bahn_delays.model import Predictor

FRONTEND_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"

StationName = Annotated[str, Query(min_length=1, max_length=100)]


class Train(BaseModel):
    train: str
    from_station: str  # may differ from the requested one, in the same city
    to_station: str
    departs: str
    arrives: str
    on_time_rate: float | None  # share of past arrivals at the destination
    runs: int  # past arrivals at the destination


class Prediction(Train):
    origin: str
    destination: str
    travel_date: date
    probabilities: dict[str, float]
    history: dict
    explanation: list[str]


def planned_arrival(travel_date: date, departs: str, arrives: str) -> datetime:
    arrival = datetime.combine(travel_date, datetime.strptime(arrives, "%H:%M").time())
    return arrival + timedelta(days=1) if arrives < departs else arrival  # runs past midnight


def create_app(history: History | None = None, predictor: Predictor | None = None) -> FastAPI:
    history = history or History()
    predictor = predictor or Predictor()
    app = FastAPI(title="Bahn Delays", description="Predicts Deutsche Bahn arrival delays.")

    @app.get("/api/stations")
    def stations() -> list[str]:
        return history.stations()

    @app.get("/api/trains")
    def trains(origin: StationName, destination: StationName, travel_date: date) -> list[Train]:
        return history.trains(origin, destination, travel_date.isoweekday())

    @app.get("/api/prediction")
    def prediction(
        origin: StationName,
        destination: StationName,
        train: Annotated[str, Query(min_length=1, max_length=30)],
        travel_date: date,
    ) -> Prediction:
        options = history.trains(origin, destination, travel_date.isoweekday())
        match = next((t for t in options if t["train"] == train), None)
        if match is None:
            raise HTTPException(404, "This train does not run on this route on that day.")

        arrives_at = match["to_station"]
        past = history.train_history(train, arrives_at)
        arrival = planned_arrival(travel_date, match["departs"], match["arrives"])
        return Prediction(
            **match,
            origin=match["from_station"],
            destination=arrives_at,
            travel_date=travel_date,
            probabilities=predictor.predict(arrives_at, train, arrival),
            history=past,
            explanation=explain(past, travel_date),
        )

    if FRONTEND_DIST.exists():
        app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
    return app
