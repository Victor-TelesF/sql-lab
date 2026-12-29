"""Compare the installed BTS flights with the monthly CSVs and exercise the failure paths."""

from argparse import ArgumentParser, Namespace
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import integration  # noqa: F401  (puts the project root on the import path)
from real_data import bts, snapshots


# First and last month of each block, the damaged tail numbers of 2001, the first months with cancellation
# codes and delay causes, the pandemic and the two months that the challenges use.
SAMPLE = ("1987-10", "1989-12", "2000-01", "2001-07", "2003-06", "2020-04", "2024-01", "2024-07", "2026-10")


def compare_month(archive_path, parquet_path):
    """Read a CSV with Polars and require the same rows, order and values in every Parquet column."""
    import polars as pl
    from polars.testing import assert_frame_equal

    with ZipFile(archive_path) as archive:
        member, = (name for name in archive.namelist() if name.endswith(".csv"))
        content = archive.read(member)
    if not content.isascii():
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            content = content.decode("latin-1").encode("utf-8")
    source = pl.read_csv(content, infer_schema=False,
                         columns=[original for original, _ in bts.FIELDS.values()])
    published = pl.read_parquet(parquet_path)
    assert published.columns == ["source_row", *bts.FIELDS]
    assert published["source_row"].to_list() == list(range(1, source.height + 1))
    for name, (original, dtype) in bts.FIELDS.items():
        values = source[original].replace("", None)
        if dtype == "DATE":
            values = values.str.to_date("%Y-%m-%d")
        elif dtype != "VARCHAR":
            values = values.cast(pl.Float64)
            assert (values.drop_nulls() == values.drop_nulls().round()).all(), (archive_path.name, name)
            values = values.cast(published[name].dtype)
        assert_frame_equal(values.alias(name).to_frame(), published.select(name))
    return source.height


def reference(months=None):
    """Compare the chosen months, or all of them, and return the number of rows compared."""
    snapshot = snapshots.current_snapshot("bts")
    flights = snapshots.dataset_root("bts") / "prepared" / snapshot.id / "flights"
    jobs = {f"{file['year']}-{file['month']:02}": snapshot.directory / file["name"] for file in snapshot.files}
    with ProcessPoolExecutor(max_workers=5, mp_context=get_context("spawn")) as workers:
        return sum(workers.map(compare_month, *zip(*(
            (path, flights / f"{month}.parquet") for month, path in sorted(jobs.items())
            if months is None or month in months
        ), strict=True)))


def population():
    """Check the Chicago departures of January and July 2024, which the BT challenges use."""
    with bts.connect() as db:
        db.execute("""
            CREATE TEMP TABLE chicago AS SELECT * FROM bts_flights
            WHERE origin IN ('MDW', 'ORD') AND (flight_date BETWEEN '2024-01-01' AND '2024-01-31'
                                                OR flight_date BETWEEN '2024-07-01' AND '2024-07-31')
        """)
        assert db.execute("""
            SELECT month(flight_date), origin, count(DISTINCT flight_date), count(*),
                   countif(cancelled = 1), count(DISTINCT cancellation_code), countif(diverted = 1),
                   countif(diversion_reached_destination = 1), countif(diversion_reached_destination = 0),
                   countif(cancelled = 1 AND departure_delay_min IS NOT NULL)
            FROM chicago GROUP BY 1, 2 ORDER BY 1, 2
        """).fetchall() == [
            (1, "MDW", 31, 5886, 491, 3, 10, 6, 4, 3),
            (1, "ORD", 31, 20321, 1420, 3, 85, 64, 21, 23),
            (7, "MDW", 31, 7884, 104, 3, 39, 37, 2, 4),
            (7, "ORD", 31, 24531, 640, 3, 108, 102, 6, 57),
        ]
        assert db.execute("""
            SELECT countif(arrival_delay_min IS NOT NULL AND (cancelled = 1 OR diverted = 1)),
                   countif(diversion_arrival_delay_min IS NOT NULL) AS diverted_with_delay,
                   countif((diversion_arrival_delay_min IS NOT NULL) IS DISTINCT FROM
                           coalesce(diverted = 1 AND diversion_reached_destination = 1, false)),
                   countif(actual_departure = '2400'), countif(actual_arrival = '2400')
            FROM chicago
        """).fetchall() == [(0, 209, 0, 4, 23)]
        assert db.execute("""
            SELECT origin, count(*) FROM (
                SELECT origin, destination_id, carrier_id
                FROM chicago
                WHERE cancelled = 0 AND diverted = 0 AND arrival_delay_min IS NOT NULL
                GROUP BY ALL
                HAVING countif(month(flight_date) = 1) >= 50 AND countif(month(flight_date) = 7) >= 50
                   AND countif(arrival_delay_min < 0) > 0 AND countif(arrival_delay_min >= 15) > 0
            ) GROUP BY origin ORDER BY origin
        """).fetchall() == [("MDW", 38), ("ORD", 115)]


def rejected(action, message):
    try:
        action()
    except ValueError as exc:
        assert message in str(exc), exc
    else:
        raise AssertionError(f"Falha esperada não ocorreu: {message}")


def reproduction():
    """Install two months in a disposable directory and require that damaged files are refused."""
    source = snapshots.current_snapshot("bts")
    lines = bts.EDITION.read_text(encoding="ascii").splitlines()
    chosen = [line for line in lines if line.startswith(("1987,10,", "2024,1,"))]
    with TemporaryDirectory() as temporary, patch.dict("os.environ", SQL_LAB_DATA_ROOT=temporary):
        edition = Path(temporary) / "edition.csv"
        edition.write_text("\n".join([lines[0], *chosen]) + "\n", encoding="ascii")
        with patch.object(bts, "EDITION", edition):
            snapshot_id = bts.acquire(Namespace(from_directory=source.directory))
            result = bts.prepare(snapshot_id)
            assert result["months"] == 2 and result["rows"] == sum(int(line.rsplit(",", 1)[1]) for line in chosen)
            root = snapshots.dataset_root("bts")
            published_at = (root / "current").stat().st_mtime_ns
            assert bts.prepare(snapshot_id) == bts.validate() == result

            altered = Path(temporary) / "altered"
            altered.mkdir()
            for file in snapshots.read_snapshot("bts", snapshot_id).files:
                copyfile(source.directory / file["name"], altered / file["name"])
            with (altered / file["name"]).open("ab") as stream:
                stream.write(b"\x00")
            rejected(lambda: bts.acquire(Namespace(from_directory=altered)), "diverge da edição aceita")

            path = root / "prepared" / snapshot_id / "flights" / "2024-01.parquet"
            with bts.connect() as db:
                db.sql("SELECT * REPLACE ((1 - cancelled)::UTINYINT AS cancelled) FROM bts_flights "
                       "WHERE flight_date >= '2024-01-01'").write_parquet(str(path.with_suffix(".new")))
            path.with_suffix(".new").replace(path)
            rejected(bts.validate, "divergente do inventário")
            assert (root / "current").stat().st_mtime_ns == published_at


def run(months=SAMPLE):
    result = bts.validate()
    assert reference(months) > 0
    population()
    reproduction()
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Compara todos os meses, em vez de uma amostra.")
    print(run(None if parser.parse_args().all else SAMPLE))
    print("PASS: BTS flights against the monthly CSVs, reproduction and refusal of damaged files")
