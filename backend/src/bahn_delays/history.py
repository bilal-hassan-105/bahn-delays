"""Builds compact tables from the raw stops and answers history questions about them.

Run: python -m bahn_delays.history
"""

from pathlib import Path

import duckdb

DATA_DIR = Path(__file__).resolve().parents[3] / "data"

# DB counts a train as punctual when it arrives less than 6 minutes late.
OUTCOMES = ["on_time", "late_6_15", "late_16_30", "late_30_plus", "canceled"]
OUTCOME_SQL = """
    CASE
        WHEN arrival_is_canceled THEN 'canceled'
        WHEN delay_min <= 5 THEN 'on_time'
        WHEN delay_min <= 15 THEN 'late_6_15'
        WHEN delay_min <= 30 THEN 'late_16_30'
        ELSE 'late_30_plus'
    END
"""

# The train list only shows trains from the current timetable, which DB changes yearly.
ROUTE_WINDOW_DAYS = 60
# Hides one-off substitute trains; a weekly train still runs about 8 times in the window.
MIN_RUNS = 4


def build(stops_glob: str, data_dir: Path) -> None:
    """Writes arrivals.parquet (one row per train arrival) and routes.parquet (trains per A→B)."""
    con = duckdb.connect()
    con.sql(
        f"""
        WITH arrivals AS (
            SELECT station_name AS station,
                   train_type || ' ' || train_number AS train,
                   arrival_planned_time AS planned_arrival,
                   arrival_is_canceled,
                   date_diff('minute', arrival_planned_time,
                             coalesce(arrival_change_time, arrival_planned_time)) AS delay_min
            FROM read_parquet($stops)
            WHERE arrival_planned_time IS NOT NULL
        )
        SELECT station, train, planned_arrival, {OUTCOME_SQL} AS outcome,
               CASE WHEN arrival_is_canceled THEN NULL ELSE delay_min END AS delay_min
        FROM arrivals
        ORDER BY station, train, planned_arrival
        """,  # noqa: S608 (constants only)
        params={"stops": stops_glob},
    ).write_parquet(str(data_dir / "arrivals.parquet"))

    con.sql(
        """
        WITH recent AS (
            SELECT * FROM read_parquet($stops)
            WHERE coalesce(departure_planned_time, arrival_planned_time) >=
                  (SELECT max(arrival_planned_time) FROM read_parquet($stops))
                  - to_days($window)
        )
        SELECT a.station_name AS from_station,
               b.station_name AS to_station,
               a.train_type || ' ' || a.train_number AS train,
               strftime(a.departure_planned_time, '%H:%M') AS departs,
               -- Construction work shifts arrival times for weeks; show the usual one.
               mode(strftime(b.arrival_planned_time, '%H:%M')) AS arrives,
               list_sort(list(DISTINCT isodow(a.departure_planned_time))) AS weekdays,
               count(*) AS runs
        FROM recent a
        -- A ride id covers a whole line for a month, so match the train and its run too.
        JOIN recent b ON a.train_line_ride_id = b.train_line_ride_id
                     AND a.train_type = b.train_type AND a.train_number = b.train_number
                     AND a.train_line_station_num < b.train_line_station_num
                     AND b.arrival_planned_time BETWEEN a.departure_planned_time
                                                    AND a.departure_planned_time + INTERVAL 12 HOUR
        GROUP BY from_station, to_station, train, departs
        HAVING count(*) >= $min_runs
        ORDER BY from_station, to_station, departs
        """,
        params={"stops": stops_glob, "window": ROUTE_WINDOW_DAYS, "min_runs": MIN_RUNS},
    ).write_parquet(str(data_dir / "routes.parquet"))


class History:
    """Read-only queries over the built tables."""

    def __init__(self, data_dir: Path = DATA_DIR):
        self._arrivals = str(data_dir / "arrivals.parquet")
        self._routes = str(data_dir / "routes.parquet")
        self._con = duckdb.connect()
        # "Berlin-Wannsee" → "Berlin", "Frankfurt (Oder)" → "Frankfurt (Oder)".
        self._con.sql(r"CREATE MACRO city(name) AS regexp_extract(name, '^[^ -]+( \([^)]+\))?')")

    def _cursor(self) -> duckdb.DuckDBPyConnection:
        # The API answers requests on several threads; a connection serves one at a time.
        return self._con.cursor()

    def stations(self) -> list[str]:
        rows = (
            self._cursor()
            .sql(
                """SELECT from_station FROM read_parquet($routes)
               UNION SELECT to_station FROM read_parquet($routes) ORDER BY 1""",
                params={"routes": self._routes},
            )
            .fetchall()
        )
        return [row[0] for row in rows]

    def trains(self, from_station: str, to_station: str, weekday: int) -> list[dict]:
        """Trains from A to B that run on the given ISO weekday (1 = Monday),
        with how often each has arrived on time where it arrives.

        Between two cities, trains to other stations in the same cities count too, since
        construction often ends a line short (the RE1 to Berlin-Wannsee, not Berlin Hbf).
        """
        rel = self._cursor().sql(
            """
            WITH candidates AS (
                SELECT * FROM read_parquet($routes)
                WHERE list_contains(weekdays, $weekday)
                  AND (from_station = $from AND to_station = $to
                       OR city($from) <> city($to)
                          AND city(from_station) = city($from) AND city(to_station) = city($to))
                -- Keep one row per train: the chosen stations first, then its usual departure.
                QUALIFY row_number() OVER (
                    PARTITION BY train
                    ORDER BY from_station = $from DESC, to_station = $to DESC, runs DESC
                ) = 1
            ),
            past AS (
                SELECT station, train, round(avg((outcome = 'on_time')::int), 3) AS on_time_rate,
                       count(*) AS runs
                FROM read_parquet($arrivals)
                WHERE station IN (SELECT to_station FROM candidates)
                GROUP BY ALL
            )
            SELECT c.train, c.from_station, c.to_station, c.departs, c.arrives,
                   p.on_time_rate, coalesce(p.runs, 0) AS runs
            FROM candidates c
            LEFT JOIN past p ON p.train = c.train AND p.station = c.to_station
            ORDER BY departs, train
            """,
            params={
                "arrivals": self._arrivals,
                "routes": self._routes,
                "from": from_station,
                "to": to_station,
                "weekday": weekday,
            },
        )
        return _records(rel)

    def train_history(self, train: str, station: str) -> dict:
        """How a train has arrived at a station: overall outcomes, by weekday and by month."""
        params = {"arrivals": self._arrivals, "train": train, "station": station}
        where = "FROM read_parquet($arrivals) WHERE train = $train AND station = $station"
        con = self._cursor()

        outcomes = dict.fromkeys(OUTCOMES, 0)
        for outcome, count in con.sql(
            f"SELECT outcome, count(*) {where} GROUP BY 1", params=params
        ).fetchall():
            outcomes[outcome] = count
        runs = sum(outcomes.values())

        by_weekday = con.sql(
            f"""SELECT isodow(planned_arrival) AS weekday,
                       round(avg((outcome = 'on_time')::int), 3) AS on_time_rate,
                       count(*) AS runs
                {where} GROUP BY 1 ORDER BY 1""",
            params=params,
        )
        by_month = con.sql(
            f"""SELECT strftime(planned_arrival, '%Y-%m') AS month,
                       round(avg((outcome = 'on_time')::int), 3) AS on_time_rate,
                       round(avg(delay_min), 1) AS avg_delay_min,
                       count(*) AS runs
                {where} GROUP BY 1 ORDER BY 1""",
            params=params,
        )
        return {
            "runs": runs,
            "outcome_rates": {k: round(v / runs, 3) if runs else 0.0 for k, v in outcomes.items()},
            "by_weekday": _records(by_weekday),
            "by_month": _records(by_month),
        }


def _records(rel: duckdb.DuckDBPyRelation) -> list[dict]:
    return [dict(zip(rel.columns, row, strict=True)) for row in rel.fetchall()]


if __name__ == "__main__":
    build(str(DATA_DIR / "stops" / "*.parquet"), DATA_DIR)
