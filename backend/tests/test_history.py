import duckdb
import pytest

from bahn_delays.history import History, build

MD, BER = "Magdeburg Hbf", "Berlin Hbf"

# A ride id covers a whole line for a month, like in the real data.
# ride, train type, number, station, stop no., planned arr, actual arr, arr canceled, planned dep
STOPS = [
    # Monday: ICE 1 Magdeburg → Berlin, arrives 10 minutes late
    ("L1", "ICE", "1", MD, 1, None, None, False, "2026-11-02 08:00"),
    ("L1", "ICE", "1", BER, 2, "2026-11-02 09:30", "2026-11-02 09:40", False, None),
    # Tuesday: on time
    ("L1", "ICE", "1", MD, 1, None, None, False, "2026-11-03 08:00"),
    ("L1", "ICE", "1", BER, 2, "2026-11-03 09:30", None, False, None),
    # Wednesday: arrival canceled
    ("L1", "ICE", "1", MD, 1, None, None, False, "2026-11-04 08:00"),
    ("L1", "ICE", "1", BER, 2, "2026-11-04 09:30", None, True, None),
    # Thursday: on time
    ("L1", "ICE", "1", MD, 1, None, None, False, "2026-11-05 08:00"),
    ("L1", "ICE", "1", BER, 2, "2026-11-05 09:30", None, False, None),
    # Friday: construction work moves the planned arrival, on time
    ("L1", "ICE", "1", MD, 1, None, None, False, "2026-11-06 08:00"),
    ("L1", "ICE", "1", BER, 2, "2026-11-06 09:50", None, False, None),
    # Monday: another train on the same line, arriving before ICE 1 leaves Magdeburg
    ("L1", "ICE", "3", BER, 2, "2026-11-02 07:50", None, False, None),
    # Tuesday: a one-off RE the other way
    ("r4", "RE", "2", BER, 1, None, None, False, "2026-11-03 12:00"),
    ("r4", "RE", "2", MD, 2, "2026-11-03 13:45", "2026-11-03 13:47", False, None),
    # June: IC 9, older than the current timetable window
    ("r5", "IC", "9", MD, 1, None, None, False, "2026-06-01 07:00"),
    ("r5", "IC", "9", BER, 2, "2026-06-01 08:30", "2026-06-01 09:15", False, None),
]
MONDAY, TUESDAY = 1, 2


@pytest.fixture
def history(tmp_path):
    stops = tmp_path / "stops.parquet"
    duckdb.sql(
        f"""
        SELECT col0 AS train_line_ride_id, col1 AS train_type, col2 AS train_number,
               col3 AS station_name, col4 AS train_line_station_num,
               col5::TIMESTAMP AS arrival_planned_time, col6::TIMESTAMP AS arrival_change_time,
               col7 AS arrival_is_canceled, col8::TIMESTAMP AS departure_planned_time,
               NULL::TIMESTAMP AS departure_change_time, false AS departure_is_canceled,
               'x' AS final_destination_station
        FROM {_values(STOPS)}
        """
    ).write_parquet(str(stops))
    build(str(stops), tmp_path)
    return History(tmp_path)


def _values(rows):
    def literal(value):
        if value is None:
            return "NULL"
        if isinstance(value, bool):
            return str(value).lower()
        return str(value) if isinstance(value, int) else f"'{value}'"

    return "(VALUES " + ", ".join("(" + ", ".join(map(literal, r)) + ")" for r in rows) + ")"


def test_stations(history):
    assert history.stations() == [BER, MD]


def test_trains_show_the_usual_arrival_time(history):
    assert history.trains(MD, BER, MONDAY) == [
        {"train": "ICE 1", "departs": "08:00", "arrives": "09:30"}
    ]


def test_trains_follow_direction(history):
    assert history.trains(BER, MD, MONDAY) == []


def test_trains_hide_one_off_runs(history):
    assert history.trains(BER, MD, TUESDAY) == []


def test_trains_skip_old_timetable(history):
    june_first = MONDAY
    assert "IC 9" not in [t["train"] for t in history.trains(MD, BER, june_first)]


def test_routes_pair_stops_of_the_same_run(history, tmp_path):
    runs = duckdb.sql(
        f"""SELECT train, runs FROM '{tmp_path}/routes.parquet'
            WHERE from_station = '{MD}' AND to_station = '{BER}'"""
    ).fetchall()
    assert runs == [("ICE 1", 5)]


def test_train_history_counts_outcomes(history):
    result = history.train_history("ICE 1", BER)

    assert result["runs"] == 5
    assert result["outcome_rates"] == {
        "on_time": 0.6,
        "late_6_15": 0.2,
        "late_16_30": 0.0,
        "late_30_plus": 0.0,
        "canceled": 0.2,
    }
    assert result["by_month"] == [
        {"month": "2026-11", "on_time_rate": 0.6, "avg_delay_min": 2.5, "runs": 5}
    ]
    assert [d["weekday"] for d in result["by_weekday"]] == [1, 2, 3, 4, 5]


def test_unknown_train_has_no_history(history):
    assert history.train_history("ICE 999", BER)["runs"] == 0
