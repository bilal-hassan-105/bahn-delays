"""Downloads the monthly DB delay files and keeps only what the app needs.

Run: python -m bahn_delays.ingest
"""

import json
import urllib.request
from pathlib import Path

import duckdb

DATASET = "https://huggingface.co/datasets/piebro/deutsche-bahn-data"
MONTHLY_FILES = f"{DATASET}/resolve/main/monthly_processed_data"
FILE_LISTING = (
    "https://huggingface.co/api/datasets/piebro/deutsche-bahn-data/tree/main/monthly_processed_data"
)
DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "stops"

# The first month only covers the ~100 busiest stations; later months cover all of
# Germany. Keeping that first station set gives every station the full history.
FIRST_MONTH = "2024-07"

# S-Bahn and buses are city transit, not trips between stations people plan ahead.
EXCLUDED_TRAIN_TYPES = ("S", "Bus")

# The source's delay_in_min is the departure delay when a stop has one, so actual
# times are kept to compute the arrival delay travellers care about.
COLUMNS = """
    station_name, train_type, train_number, final_destination_station,
    train_line_ride_id, train_line_station_num,
    arrival_planned_time, arrival_change_time, arrival_is_canceled,
    departure_planned_time, departure_change_time, departure_is_canceled
"""


def available_months() -> list[str]:
    with urllib.request.urlopen(FILE_LISTING, timeout=30) as response:  # noqa: S310 (fixed https URL)
        files = json.load(response)
    return sorted(f["path"].split("data-")[1].removesuffix(".parquet") for f in files)


def ingest_month(source: str, out: Path, stations_from: Path | None = None) -> None:
    """Copies one month's stops into `out`, limited to the stations found in `stations_from`."""
    station_filter = (
        "AND station_name IN (SELECT DISTINCT station_name FROM read_parquet($stations))"
        if stations_from
        else ""
    )
    params = {"source": source, "excluded": list(EXCLUDED_TRAIN_TYPES)}
    if stations_from:
        params["stations"] = str(stations_from)

    tmp = out.with_suffix(".tmp")
    con = duckdb.connect()
    con.sql(
        f"SELECT {COLUMNS} FROM read_parquet($source)"  # noqa: S608 (constants only)
        " WHERE station_name IS NOT NULL AND NOT list_contains($excluded, train_type)"
        f" {station_filter}",
        params=params,
    ).write_parquet(str(tmp))
    tmp.rename(out)  # a half-written month never looks complete


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    first = DATA_DIR / f"{FIRST_MONTH}.parquet"
    for month in available_months():
        out = DATA_DIR / f"{month}.parquet"
        if out.exists():
            continue
        print(f"Ingesting {month} ...", flush=True)
        stations_from = None if month == FIRST_MONTH else first
        ingest_month(f"{MONTHLY_FILES}/data-{month}.parquet", out, stations_from)


if __name__ == "__main__":
    main()
