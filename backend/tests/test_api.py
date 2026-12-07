from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient

from bahn_delays.api import create_app, planned_arrival

MD, BER, WANNSEE = "Magdeburg Hbf", "Berlin Hbf", "Berlin-Wannsee"
FRIDAY = "2026-12-11"
HISTORY = {
    "runs": 120,
    "outcome_rates": {"on_time": 0.7},
    "by_weekday": [],
    "by_month": [],
}


TRAIN = {
    "train": "ICE 1",
    "from_station": MD,
    "to_station": BER,
    "departs": "08:00",
    "arrives": "09:30",
    "on_time_rate": 0.7,
    "runs": 120,
}
# A line that ends short of the chosen station, elsewhere in the same city.
SHORT = {**TRAIN, "train": "RE 1", "to_station": WANNSEE, "departs": "08:10", "arrives": "09:40"}


class FakeHistory:
    def stations(self):
        return [BER, MD]

    def trains(self, origin, destination, weekday):
        if (origin, destination, weekday) == (MD, BER, 5):
            return [TRAIN, SHORT]
        return []

    def train_history(self, train, station):
        return HISTORY


class FakePredictor:
    def __init__(self):
        self.calls = []

    def predict(self, station, train, planned):
        self.calls.append((station, train, planned))
        return {"on_time": 0.62, "late_6_15": 0.2, "late_16_30": 0.1, "late_30_plus": 0.05}


@pytest.fixture
def predictor():
    return FakePredictor()


@pytest.fixture
def client(predictor):
    return TestClient(create_app(FakeHistory(), predictor))


def test_stations(client):
    assert client.get("/api/stations").json() == [BER, MD]


def test_trains_for_a_date(client):
    response = client.get(
        "/api/trains", params={"origin": MD, "destination": BER, "travel_date": FRIDAY}
    )
    assert response.json() == [TRAIN, SHORT]


def test_prediction_uses_the_destination_arrival(client, predictor):
    params = {"origin": MD, "destination": BER, "train": "ICE 1", "travel_date": FRIDAY}

    body = client.get("/api/prediction", params=params).json()

    assert predictor.calls == [(BER, "ICE 1", datetime(2026, 12, 11, 9, 30))]
    assert body["probabilities"]["on_time"] == 0.62
    assert body["explanation"][0].startswith("On time in 70% of 120 arrivals")


def test_prediction_uses_where_the_train_really_arrives(client, predictor):
    params = {"origin": MD, "destination": BER, "train": "RE 1", "travel_date": FRIDAY}

    body = client.get("/api/prediction", params=params).json()

    assert predictor.calls == [(WANNSEE, "RE 1", datetime(2026, 12, 11, 9, 40))]
    assert body["destination"] == WANNSEE


def test_prediction_rejects_trains_not_on_the_route(client):
    params = {"origin": MD, "destination": BER, "train": "ICE 9", "travel_date": FRIDAY}
    assert client.get("/api/prediction", params=params).status_code == 404


def test_rejects_bad_input(client):
    params = {"origin": "", "destination": BER, "travel_date": "not-a-date"}
    assert client.get("/api/trains", params=params).status_code == 422


def test_arrival_after_midnight_is_next_day():
    assert planned_arrival(date(2026, 12, 11), "23:19", "00:41") == datetime(2026, 12, 12, 0, 41)
