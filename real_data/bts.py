"""Install the BTS reporting-carrier departures from Chicago in two months of 2024."""

import csv
import errno
import hashlib
from io import StringIO, TextIOWrapper
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from . import snapshots


SOURCE = "bts"
PRODUCT = "On_Time_Reporting_Carrier_On_Time_Performance"
BASE = "https://www.transtats.bts.gov/PREZIP/"
PARAMETERS = dict(product="Reporting Carrier On-Time Performance", year=2024, months=[1, 7],
                  origins=["MDW", "ORD"])
ARCHIVES = {
    f"{PRODUCT}_1987_present_2024_1.zip": (
        1, 27_573_265, "fe089b45523f9d4ac0ccd0e176a543d274e914ee5ae5bd384dbaafc7dc06ebfd",
    ),
    f"{PRODUCT}_1987_present_2024_7.zip": (
        7, 34_427_174, "4d992fee134137b3fa43094d7e8cf4a8e6feaa6a422cffb4063f1ed6c7f3f731",
    ),
}
# Canonical projection produced independently from the nationwide CSVs with Polars.
FLIGHTS_SHA256 = "6a9815a0a44580dc90210d06475d4a934b5a733a5199fed306468205ea7424b7"
PARQUET = "flights.parquet"
FIELDS = {
    "flight_date": ("FlightDate", "DATE"),
    "carrier_id": ("DOT_ID_Reporting_Airline", "UINTEGER"),
    "carrier": ("Reporting_Airline", "VARCHAR"),
    "flight_number": ("Flight_Number_Reporting_Airline", "VARCHAR"),
    "origin_id": ("OriginAirportID", "UINTEGER"),
    "origin": ("Origin", "VARCHAR"),
    "destination_id": ("DestAirportID", "UINTEGER"),
    "destination": ("Dest", "VARCHAR"),
    "scheduled_departure": ("CRSDepTime", "VARCHAR"),
    "actual_departure": ("DepTime", "VARCHAR"),
    "departure_delay_min": ("DepDelay", "SMALLINT"),
    "scheduled_arrival": ("CRSArrTime", "VARCHAR"),
    "actual_arrival": ("ArrTime", "VARCHAR"),
    "arrival_delay_min": ("ArrDelay", "SMALLINT"),
    "cancelled": ("Cancelled", "UTINYINT"),
    "cancellation_code": ("CancellationCode", "VARCHAR"),
    "diverted": ("Diverted", "UTINYINT"),
    "diversion_reached_destination": ("DivReachedDest", "UTINYINT"),
    "diversion_arrival_delay_min": ("DivArrDelay", "SMALLINT"),
}
SCHEMA = {"source_row": "UINTEGER", **{name: dtype for name, (_, dtype) in FIELDS.items()}}


def configure(parser):
    parser.description = "Partidas de ORD e MDW em janeiro e julho de 2024."


def _check_file(file):
    name = file["name"]
    expected = ARCHIVES[name]
    if (file["month"], file["bytes"], file["sha256"]) != expected or file["url"] != BASE + name:
        raise ValueError(f"O ZIP da BTS diverge do piloto: {name}.")


def acquire(args):
    def collect(directory):
        for name, (month, _, _) in ARCHIVES.items():
            file = snapshots.download(directory, name, BASE + name, month=month)
            _check_file(file)
            yield file

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _check_source(snapshot):
    if snapshot.parameters != PARAMETERS or {file["name"] for file in snapshot.files} != ARCHIVES.keys():
        raise ValueError("Recorte ou procedência BTS divergente.")
    for file in snapshot.files:
        _check_file(file)


def _database():
    import duckdb

    return duckdb.connect(config=dict(threads=1, autoinstall_known_extensions=False,
                                      autoload_known_extensions=False))


def _parquet(snapshot):
    return snapshots.dataset_root(SOURCE) / "prepared" / snapshot.id / PARQUET


def _project_file(path, month, writer):
    member = f"{PRODUCT}_(1987_present)_2024_{month}.csv"
    with ZipFile(path) as archive, TextIOWrapper(
        archive.open(member), encoding="utf-8-sig", newline="",
    ) as stream:
        records = csv.reader(stream, strict=True)
        header = next(records)
        columns = [header.index(original) for original, _ in FIELDS.values()]
        origin = header.index("Origin")
        for source_row, record in enumerate(records, start=1):
            if record[origin] in PARAMETERS["origins"]:
                writer.writerow((source_row, *(record[index] for index in columns)))


def _write(snapshot, directory):
    csv_path = directory / "flights.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(SCHEMA)
        for name, (month, _, _) in ARCHIVES.items():
            _project_file(snapshot.directory / name, month, writer)
    with _database() as db:
        flights = db.read_csv(str(csv_path), columns=SCHEMA, header=True,
                              delimiter=",", quotechar='"', escapechar='"')
        flights.order("date_trunc('month', flight_date), source_row").write_parquet(
            str(directory / PARQUET), compression="zstd",
        )
    csv_path.unlink()


def _digest(db):
    rows = db.execute("SELECT * FROM bts_flights ORDER BY date_trunc('month', flight_date), source_row")
    result = hashlib.sha256()
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    while batch := rows.fetchmany(8192):
        writer.writerows(batch)
        result.update(buffer.getvalue().encode("utf-8"))
        buffer.seek(0)
        buffer.truncate()
    return result.hexdigest()


def _validate(snapshot, path):
    with _database() as db:
        flights = db.read_parquet(str(path))
        if list(zip(flights.columns, map(str, flights.types))) != list(SCHEMA.items()):
            raise ValueError("Estrutura do Parquet BTS divergente.")
        flights.create_view("bts_flights")
        if _digest(db) != FLIGHTS_SHA256:
            raise ValueError("Registros do Parquet BTS divergem da leitura independente.")
        rows, cancelled, diverted, carriers, routes = db.execute("""
            SELECT count(*), countif(cancelled = 1), countif(diverted = 1),
                   count(DISTINCT carrier_id), count(DISTINCT (origin_id, destination_id))
            FROM bts_flights
        """).fetchone()
    return dict(snapshot_id=snapshot.id, rows=rows, cancelled=cancelled, diverted=diverted,
                carriers=carriers, routes=routes, parquet_bytes=path.stat().st_size,
                parquet_sha256=snapshots.sha256(path))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    _check_source(snapshot)
    path = _parquet(snapshot)
    releases = path.parent.parent
    releases.mkdir(parents=True, exist_ok=True)
    if not path.parent.exists():
        with TemporaryDirectory(prefix=".preparing-", dir=releases) as temporary:
            staging = Path(temporary)
            _write(snapshot, staging)
            _validate(snapshot, staging / PARQUET)
            try:
                staging.rename(path.parent)
            except OSError as exc:
                if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                    raise
    result = _validate(snapshot, path)
    snapshots.publish_pointer(snapshot)
    return result


def validate():
    snapshot = snapshots.current_snapshot(SOURCE, verify=True)
    _check_source(snapshot)
    return _validate(snapshot, _parquet(snapshot))


def connect():
    """Open the offline bts_flights DuckDB view."""
    path = _parquet(snapshots.current_snapshot(SOURCE))
    db = _database()
    try:
        db.read_parquet(str(path)).create_view("bts_flights")
    except Exception:
        db.close()
        raise
    return db
