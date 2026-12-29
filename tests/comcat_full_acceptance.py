"""Compare comcat_full with an independent DuckDB reading of the USGS CSV files, offline."""

from argparse import ArgumentParser
from shutil import copytree
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import duckdb

from integration import database, lab
from real_data import comcat_full, postgres, snapshots


# Totals computed on both sides, by month. Sums of scaled integers avoid floating-point order effects.
MEASURES = """count(*), count({mag}), sum(round({mag}::numeric(9,4)*100)), sum(round({lat}::numeric(9,4)*100)),
    sum(round({lon}::numeric(9,4)*100)), count({depth}), sum(round({depth}::numeric(9,4)*10)), count({nst}), sum({nst}),
    count(*) FILTER (WHERE status='automatic'), count(DISTINCT {net}), sum(length({id})), sum(length(place))"""


def reference(snapshot):
    names = dict(mag="mag", lat="latitude", lon="longitude", depth="depth", nst="nst", net="net", id="id")
    files = [str(snapshot.directory / file["name"]) for file in snapshot.files]
    with duckdb.connect() as db:
        rows = db.execute(f"""
            SELECT strftime("time" AT TIME ZONE 'UTC', '%Y-%m') AS month, {MEASURES.format(**names)}
            FROM read_csv(?, header=true, types={{'time': 'TIMESTAMPTZ', 'nst': 'BIGINT', 'mag': 'DECIMAL(9,4)',
                'latitude': 'DECIMAL(9,4)', 'longitude': 'DECIMAL(9,4)', 'depth': 'DECIMAL(9,4)'}})
            GROUP BY month ORDER BY month;""", [files]).fetchall()
    return [tuple(value if isinstance(value, str) else int(value or 0) for value in row) for row in rows]


def published_totals():
    names = dict(mag="magnitude", lat="latitude", lon="longitude", depth="depth_km", nst="station_count",
                 net="network", id="event_id")
    result = postgres.query(f"""
        SELECT to_char(origin_at AT TIME ZONE 'UTC', 'YYYY-MM') AS month, {MEASURES.format(**names)}
        FROM comcat_full.events GROUP BY month ORDER BY month;""")
    return [(month, *(int(value or 0) for value in values))
            for month, *values in (line.split("|") for line in result.splitlines())]


def verify_snapshot(snapshot_id):
    source = snapshots.read_snapshot("comcat_full", snapshot_id, verify=True)
    expected = reference(source)
    with database(), TemporaryDirectory(prefix="comcat-full-") as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        copytree(source.directory, snapshots.dataset_root("comcat_full") / "snapshots" / source.id)
        lab.start_postgres()
        result = comcat_full.prepare(source.id)
        assert published_totals() == expected and sum(row[1] for row in expected) == result["event_rows"]
        publication = "SELECT snapshot_id, published_at FROM comcat_full.dataset;"

        # A failed replacement must keep the previous publication.
        postgres.query("""
            UPDATE comcat_full.dataset SET snapshot_id=repeat('0', 64);
            CREATE FUNCTION comcat_full.reject_test() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'Falha de inserção para teste'; END; $$;
            CREATE TRIGGER reject_test BEFORE INSERT ON comcat_full.events
            FOR EACH STATEMENT EXECUTE FUNCTION comcat_full.reject_test();
        """)
        previous = postgres.query(publication)
        try:
            comcat_full.prepare(source.id)
        except subprocess.CalledProcessError as exc:
            assert "Falha de inserção para teste" in exc.stderr
        else:
            raise AssertionError("A preparação ignorou a falha de inserção.")
        assert postgres.query(publication) == previous and published_totals() == expected
        postgres.query(f"DROP TRIGGER reject_test ON comcat_full.events; "
                       f"UPDATE comcat_full.dataset SET snapshot_id='{source.id}';")

        before = postgres.query(publication)
        assert comcat_full.prepare(source.id) == result and postgres.query(publication) == before
        postgres.query("UPDATE comcat_full.events SET depth_km=depth_km+1 "
                       "WHERE event_id=(SELECT min(event_id) FROM comcat_full.events WHERE depth_km IS NOT NULL);")
        try:
            comcat_full.validate()
        except subprocess.CalledProcessError as exc:
            assert "Dados publicados divergem do snapshot" in exc.stderr
        else:
            raise AssertionError("A validação aceitou alterações nos dados publicados.")
    return result


def run():
    result = comcat_full.validate()
    source = snapshots.read_snapshot("comcat_full", result["snapshot_id"])
    assert published_totals() == reference(source)
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="Verifica o snapshot em um banco descartável antes de instalá-lo.")
    args = parser.parse_args()
    print(verify_snapshot(args.snapshot) if args.snapshot else run())
    print("PASS: ComCat complete catalog against the USGS CSV files")
