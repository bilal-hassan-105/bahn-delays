import duckdb

from bahn_delays.ingest import ingest_month

ROWS = """
    SELECT * FROM (VALUES
        ('Magdeburg Hbf', 'ICE', '1234', 'Berlin Hauptbahnhof', 'r1', 1, 3),
        ('Magdeburg Hbf', 'S',   '42',   'Schönebeck',          'r2', 1, 0),
        ('Magdeburg Hbf', 'Bus', '7',    'Halle',               'r3', 1, 0),
        ('Kleinstadt',    'RE',  '99',   'Magdeburg Hbf',       'r4', 2, 5),
        (NULL,            'RE',  '98',   'Magdeburg Hbf',       'r5', 1, 0)
    ) AS t(station_name, train_type, train_number, final_destination_station,
           train_line_ride_id, train_line_station_num, delay_in_min)
"""


def write_month(path):
    con = duckdb.connect()
    con.sql(
        f"""SELECT *, NULL::TIMESTAMP AS arrival_planned_time,
                   NULL::TIMESTAMP AS arrival_change_time,
                   NULL::TIMESTAMP AS departure_planned_time,
                   NULL::TIMESTAMP AS departure_change_time,
                   false AS arrival_is_canceled, false AS departure_is_canceled,
                   'ignored' AS eva
            FROM ({ROWS})"""
    ).write_parquet(str(path))


def read_trains(path):
    rows = duckdb.sql(f"SELECT train_type || train_number FROM '{path}' ORDER BY 1").fetchall()
    return [row[0] for row in rows]


def test_drops_city_transit_and_unknown_stations(tmp_path):
    source, out = tmp_path / "source.parquet", tmp_path / "out.parquet"
    write_month(source)

    ingest_month(str(source), out)

    assert read_trains(out) == ["ICE1234", "RE99"]


def test_keeps_only_stations_from_the_first_month(tmp_path):
    first, source, out = tmp_path / "first.parquet", tmp_path / "s.parquet", tmp_path / "o.parquet"
    duckdb.sql("SELECT 'Magdeburg Hbf' AS station_name").write_parquet(str(first))
    write_month(source)

    ingest_month(str(source), out, stations_from=first)

    assert read_trains(out) == ["ICE1234"]


def test_keeps_only_needed_columns(tmp_path):
    source, out = tmp_path / "source.parquet", tmp_path / "out.parquet"
    write_month(source)

    ingest_month(str(source), out)

    columns = [c[0] for c in duckdb.sql(f"DESCRIBE SELECT * FROM '{out}'").fetchall()]
    assert "eva" not in columns
    assert "delay_in_min" not in columns
    assert "arrival_change_time" in columns
