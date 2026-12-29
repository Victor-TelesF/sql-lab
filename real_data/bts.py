"""Every BTS reporting-carrier flight since 1987 that TranStats distributes as monthly files."""

from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import csv
import errno
import json
import os
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from . import snapshots


SOURCE = "bts"
PRODUCT = "On_Time_Reporting_Carrier_On_Time_Performance"
BASE = "https://www.transtats.bts.gov/PREZIP/"
# One line per monthly ZIP of the accepted edition. The row counts come from the line counts of the CSVs.
EDITION = Path(__file__).with_name("bts_archives.csv")
PARAMETERS = dict(product="Reporting Carrier On-Time Performance", first_month="1987-10", last_month="2026-10",
                  missing_years=list(range(1990, 2000)), origins="all")
FLIGHTS = "flights"
INVENTORY = "inventory.json"
WORKERS = 6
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
    "origin_city": ("OriginCityName", "VARCHAR"),
    "origin_state": ("OriginState", "VARCHAR"),
    "destination_city": ("DestCityName", "VARCHAR"),
    "destination_state": ("DestState", "VARCHAR"),
    "tail_number": ("Tail_Number", "VARCHAR"),
    "distance_miles": ("Distance", "SMALLINT"),
    "scheduled_elapsed_min": ("CRSElapsedTime", "SMALLINT"),
    "actual_elapsed_min": ("ActualElapsedTime", "SMALLINT"),
    "air_time_min": ("AirTime", "SMALLINT"),
    "taxi_out_min": ("TaxiOut", "SMALLINT"),
    "taxi_in_min": ("TaxiIn", "SMALLINT"),
    "wheels_off": ("WheelsOff", "VARCHAR"),
    "wheels_on": ("WheelsOn", "VARCHAR"),
    "carrier_delay_min": ("CarrierDelay", "SMALLINT"),
    "weather_delay_min": ("WeatherDelay", "SMALLINT"),
    "nas_delay_min": ("NASDelay", "SMALLINT"),
    "security_delay_min": ("SecurityDelay", "SMALLINT"),
    "late_aircraft_delay_min": ("LateAircraftDelay", "SMALLINT"),
    "diversion_landings": ("DivAirportLandings", "UTINYINT"),
    "diversion_elapsed_min": ("DivActualElapsedTime", "SMALLINT"),
    "diversion_distance_miles": ("DivDistance", "SMALLINT"),
}
SCHEMA = {"source_row": "UINTEGER", **{name: dtype for name, (_, dtype) in FIELDS.items()}}


def configure(parser):
    parser.description = "Todos os arquivos mensais de voos do TranStats: 1987 a 1989 e 2000 a outubro de 2026."
    parser.add_argument("--from-directory", type=Path, help="Pasta com os ZIPs mensais já baixados.")


def _edition():
    """Return the expected (year, month, bytes, sha256, rows) of each monthly ZIP, by file name."""
    with EDITION.open(encoding="ascii", newline="") as stream:
        return {f"{PRODUCT}_1987_present_{line['year']}_{line['month']}.zip": (
            int(line["year"]), int(line["month"]), int(line["bytes"]), line["sha256"], int(line["rows"]),
        ) for line in csv.DictReader(stream)}


def _check_file(file, edition):
    name = file["name"]
    if (file["year"], file["month"], file["bytes"], file["sha256"]) != edition[name][:4] or file["url"] != BASE + name:
        raise ValueError(f"O ZIP da BTS diverge da edição aceita: {name}.")


def acquire(args):
    edition = _edition()

    def collect(directory):
        def obtain(name):
            year, month, *_ = edition[name]
            if args.from_directory is None:
                file = snapshots.download(directory, name, BASE + name, year=year, month=month)
            else:
                origin, path = args.from_directory / name, directory / name
                try:
                    os.link(origin, path)  # no second copy of several gigabytes on the same disk
                except OSError:
                    copyfile(origin, path)
                file = dict(name=name, url=BASE + name, bytes=path.stat().st_size, sha256=snapshots.sha256(path),
                            year=year, month=month, acquisition="local import")
            _check_file(file, edition)
            return file

        with ThreadPoolExecutor(max_workers=WORKERS) as workers:
            yield from workers.map(obtain, edition)

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _check_source(snapshot):
    edition = _edition()
    if snapshot.parameters != PARAMETERS or {file["name"] for file in snapshot.files} != edition.keys():
        raise ValueError("Recorte ou procedência BTS divergente.")
    for file in snapshot.files:
        _check_file(file, edition)
    return edition


def _database():
    import duckdb

    return duckdb.connect(config=dict(threads=1, autoinstall_known_extensions=False,
                                      autoload_known_extensions=False))


def _prepared(snapshot):
    return snapshots.dataset_root(SOURCE) / "prepared" / snapshot.id


def _extract(archive_path, target):
    """Write the CSV of a monthly ZIP as UTF-8 and return its header."""
    with ZipFile(archive_path) as archive:
        member, = (name for name in archive.namelist() if name.endswith(".csv"))
        content = archive.read(member)
    try:
        content.decode("utf-8")
    except UnicodeDecodeError:
        # Files of 2001 have damaged tail numbers with bytes above 127. Latin-1 keeps each byte distinguishable.
        content = content.decode("latin-1").encode("utf-8")
    target.write_bytes(content)
    return next(csv.reader([content[:content.index(b"\n")].decode("ascii")]))


def _convert(archive_path, year, month, rows, directory):
    """Convert one monthly ZIP to Parquet, keeping the order of the CSV."""
    csv_path = directory / f"{year}-{month:02}.csv"
    path = directory / f"{year}-{month:02}.parquet"
    header = [name or "trailing" for name in _extract(archive_path, csv_path)]
    projection = ", ".join(f'"{original}"::{dtype} AS {name}' for name, (original, dtype) in FIELDS.items())
    with _database() as db:
        db.read_csv(str(csv_path), columns=dict.fromkeys(header, "VARCHAR"), header=True, delimiter=",",
                    quotechar='"', escapechar='"', auto_detect=False).create_view("source")
        db.sql(f"SELECT (row_number() OVER ())::UINTEGER AS source_row, {projection} FROM source").write_parquet(
            str(path), compression="zstd",
        )
        found, first, last = db.execute(
            "SELECT count(*), min(flight_date), max(flight_date) FROM read_parquet(?)", [str(path)],
        ).fetchone()
    csv_path.unlink()
    if found != rows or {(day.year, day.month) for day in (first, last)} != {(year, month)}:
        raise ValueError(f"Registros divergentes no arquivo BTS de {year}-{month:02}: {found} de {rows}.")
    return dict(name=path.name, rows=found, bytes=path.stat().st_size, sha256=snapshots.sha256(path))


def _write(snapshot, edition, staging):
    flights = staging / FLIGHTS
    flights.mkdir()
    with ProcessPoolExecutor(max_workers=WORKERS) as workers:
        jobs = [workers.submit(_convert, snapshot.directory / name, year, month, rows, flights)
                for name, (year, month, _, _, rows) in edition.items()]
        inventory = sorted((job.result() for job in jobs), key=lambda file: file["name"])
    (staging / INVENTORY).write_text(json.dumps(inventory, indent=1) + "\n", encoding="ascii")


def _view(db, prepared):
    files = sorted(str(path) for path in (prepared / FLIGHTS).glob("*.parquet"))
    db.read_parquet(files).create_view("bts_flights")


def _validate(snapshot, edition, prepared):
    inventory = json.loads((prepared / INVENTORY).read_text(encoding="ascii"))
    expected = {f"{year}-{month:02}.parquet": rows for year, month, _, _, rows in edition.values()}
    if ({file["name"]: file["rows"] for file in inventory} != expected
            or {path.name for path in (prepared / FLIGHTS).iterdir()} != expected.keys()):
        raise ValueError("Meses ou contagens divergentes no Parquet BTS.")
    for file in inventory:
        path = prepared / FLIGHTS / file["name"]
        if (path.stat().st_size, snapshots.sha256(path)) != (file["bytes"], file["sha256"]):
            raise ValueError(f"Parquet BTS divergente do inventário: {file['name']}.")
    with _database() as db:
        db.execute(f"SET threads = {WORKERS}")
        _view(db, prepared)
        flights = db.table("bts_flights")
        if list(zip(flights.columns, map(str, flights.types))) != list(SCHEMA.items()):
            raise ValueError("Estrutura do Parquet BTS divergente.")
        rows, cancelled, diverted, carriers, airports = db.execute("""
            SELECT count(*), countif(cancelled = 1), countif(diverted = 1), count(DISTINCT carrier_id),
                   (SELECT count(*) FROM (SELECT origin_id FROM bts_flights UNION SELECT destination_id FROM bts_flights))
            FROM bts_flights
        """).fetchone()
    if rows != sum(expected.values()):
        raise ValueError("Total de registros divergente no Parquet BTS.")
    return dict(snapshot_id=snapshot.id, months=len(expected), rows=rows, cancelled=cancelled, diverted=diverted,
                carriers=carriers, airports=airports, parquet_bytes=sum(file["bytes"] for file in inventory))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    edition = _check_source(snapshot)
    prepared = _prepared(snapshot)
    prepared.parent.mkdir(parents=True, exist_ok=True)
    if not prepared.exists():
        with TemporaryDirectory(prefix=".preparing-", dir=prepared.parent) as temporary:
            staging = Path(temporary) / snapshot.id
            staging.mkdir()
            _write(snapshot, edition, staging)
            _validate(snapshot, edition, staging)
            try:
                staging.rename(prepared)
            except OSError as exc:
                if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                    raise
    result = _validate(snapshot, edition, prepared)
    snapshots.publish_pointer(snapshot)
    return result


def validate():
    snapshot = snapshots.current_snapshot(SOURCE, verify=True)
    return _validate(snapshot, _check_source(snapshot), _prepared(snapshot))


def connect():
    """Open the offline bts_flights DuckDB view, with one Parquet file per month."""
    db = _database()
    try:
        db.execute(f"SET threads = {os.cpu_count() or 1}")
        _view(db, _prepared(snapshots.current_snapshot(SOURCE)))
    except Exception:
        db.close()
        raise
    return db
