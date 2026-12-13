"""Local DuckDB views over official Yellow Taxi Parquet partitions."""

from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from . import snapshots


SOURCE = "tlc"
CDN = "https://d37ci6vzurychx.cloudfront.net"
ZONES = "taxi_zone_lookup.csv"
REQUIRED_COLUMNS = {
    "tpep_pickup_datetime", "tpep_dropoff_datetime", "PULocationID", "DOLocationID",
    "trip_distance", "fare_amount", "total_amount", "payment_type", "tip_amount", "passenger_count",
}


def configure(parser):
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--months", type=int, choices=range(1, 13), nargs="+", default=range(1, 13))


def _database():
    import duckdb

    return duckdb.connect(config=dict(
        autoinstall_known_extensions=False, autoload_known_extensions=False,
    ))


def _month(db, path, year, month):
    relation = db.read_parquet(str(path))
    if missing := REQUIRED_COLUMNS.difference(relation.columns):
        raise ValueError(f"Campos ausentes em {path.name}: {sorted(missing)}")
    first = date(year, month, 1)
    final = date(year, month, monthrange(year, month)[1])
    rows, covered_days = db.execute("""
        SELECT count(*), count(DISTINCT tpep_pickup_datetime::date)
        FILTER (WHERE tpep_pickup_datetime::date BETWEEN ? AND ?)
        FROM read_parquet(?)
    """, [first, final, str(path)]).fetchone()
    if covered_days != final.day:
        raise ValueError(f"Cobertura incompleta em {path.name}: {covered_days} dias de {final.day}.")
    return rows


def acquire(args):
    date(args.year, 1, 1)
    months = sorted(set(args.months))
    parameters = dict(year=args.year, months=months, vehicle="yellow")

    def collect(directory):
        def download_month(month):
            name = f"yellow_tripdata_{args.year}-{month:02}.parquet"
            return snapshots.download(directory, name, f"{CDN}/trip-data/{name}", month=month)

        first = download_month(months[0])
        with _database() as db:
            _month(db, directory / first["name"], args.year, months[0])
        yield first
        yield snapshots.download(directory, ZONES, f"{CDN}/misc/{ZONES}")
        with ThreadPoolExecutor(max_workers=4) as workers:
            yield from workers.map(download_month, months[1:])

    return snapshots.acquire(SOURCE, parameters, collect)


def _connect(snapshot):
    db = _database()
    try:
        files = [str(snapshot.directory / file["name"]) for file in snapshot.files if "month" in file]
        trips = db.read_parquet(files, union_by_name=True, filename=True)
        trips.project("*, regexp_extract(filename, '([0-9]{4}-[0-9]{2})[.]parquet$', 1) AS source_month").create_view(
            "yellow_trips",
        )
        db.read_csv(str(snapshot.directory / ZONES), header=True).create_view("taxi_zones")
    except Exception:
        db.close()
        raise
    return db


def connect():
    """Return a DuckDB connection with views over the published local files."""
    return _connect(snapshots.current_snapshot(SOURCE))


def _validate(snapshot):
    months = snapshot.parameters["months"]
    declared = [file["month"] for file in snapshot.files if "month" in file]
    if sorted(declared) != months or not any(file["name"] == ZONES for file in snapshot.files):
        raise ValueError("Partições ou cadastro de zonas ausentes no manifesto.")
    with _connect(snapshot) as db:
        monthly = {
            file["month"]: _month(db, snapshot.directory / file["name"], snapshot.parameters["year"], file["month"])
            for file in snapshot.files if "month" in file
        }
        zones, distinct_zones = db.execute("SELECT count(*), count(DISTINCT LocationID) FROM taxi_zones").fetchone()
        if zones != distinct_zones or not zones:
            raise ValueError("Identificadores ausentes ou duplicados no cadastro de zonas.")
        trips, unmatched_pickup, unmatched_dropoff = db.execute("""
            SELECT count(*), count(*) FILTER (WHERE p.LocationID IS NULL),
                   count(*) FILTER (WHERE d.LocationID IS NULL)
            FROM yellow_trips t
            LEFT JOIN taxi_zones p ON t.PULocationID = p.LocationID
            LEFT JOIN taxi_zones d ON t.DOLocationID = d.LocationID
        """).fetchone()
        if trips != sum(monthly.values()):
            raise ValueError("O vínculo com zonas altera a cardinalidade da carga.")
        return dict(snapshot_id=snapshot.id, trips=trips, zones=zones, monthly=monthly,
                    unmatched_pickup=unmatched_pickup, unmatched_dropoff=unmatched_dropoff)


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    statistics = _validate(snapshot)
    snapshots.publish_pointer(snapshot)
    return statistics


def validate():
    return _validate(snapshots.current_snapshot(SOURCE, verify=True))


# PostgreSQL copy: same columns and types as the materialisation of 06/12/2026.
PG_COLUMNS = (
    ("vendorid", "VendorID", "integer"), ("tpep_pickup_datetime", "tpep_pickup_datetime", "timestamp"),
    ("tpep_dropoff_datetime", "tpep_dropoff_datetime", "timestamp"), ("passenger_count", "passenger_count", "bigint"),
    ("trip_distance", "trip_distance", "double precision"), ("ratecodeid", "RatecodeID", "bigint"),
    ("store_and_fwd_flag", "store_and_fwd_flag", "text"), ("pulocationid", "PULocationID", "integer"),
    ("dolocationid", "DOLocationID", "integer"), ("payment_type", "payment_type", "bigint"),
    ("fare_amount", "fare_amount", "double precision"), ("extra", "extra", "double precision"),
    ("mta_tax", "mta_tax", "double precision"), ("tip_amount", "tip_amount", "double precision"),
    ("tolls_amount", "tolls_amount", "double precision"),
    ("improvement_surcharge", "improvement_surcharge", "double precision"),
    ("total_amount", "total_amount", "double precision"),
    ("congestion_surcharge", "congestion_surcharge", "double precision"),
    ("airport_fee", "Airport_fee", "double precision"),
)


def publish_postgres(snapshot_id):
    """Copy a published snapshot into the PostgreSQL schema tlc in one transaction.

    Connection settings come from the libpq environment (PGHOST, PGUSER, ...).
    An existing tlc schema is left untouched.
    """
    import json
    from tempfile import TemporaryDirectory

    import psycopg

    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id)
    year = snapshot.parameters["year"]
    months = sorted((file for file in snapshot.files if "month" in file), key=lambda file: file["month"])
    names = ", ".join(name for name, _, _ in PG_COLUMNS) + ", source_month"
    source = ", ".join(origin for _, origin, _ in PG_COLUMNS)
    expected = 0
    with _database() as db, psycopg.connect("") as pg, TemporaryDirectory() as temporary:
        cursor = pg.cursor()
        if cursor.execute("SELECT to_regclass('tlc.dataset') IS NOT NULL").fetchone()[0]:
            return dict(snapshot_id=snapshot_id, postgres="preservada")
        cursor.execute("CREATE SCHEMA IF NOT EXISTS tlc")
        cursor.execute("CREATE TABLE tlc.yellow_trips ("
                       + ", ".join(f"{name} {kind}" for name, _, kind in PG_COLUMNS) + ", source_month text)")
        cursor.execute("CREATE TABLE tlc.taxi_zones (locationid integer PRIMARY KEY, borough text, "
                       "zone text, service_zone text)")
        cursor.execute("CREATE TABLE tlc.dataset (snapshot_id text NOT NULL, manifest jsonb NOT NULL)")
        csv = f"{temporary}/month.csv"
        for file in months:
            label = f"{year}-{file['month']:02}"
            path = str(snapshot.directory / file["name"])
            expected += db.execute("SELECT count(*) FROM read_parquet(?)", [path]).fetchone()[0]
            db.execute(f"COPY (SELECT {source}, '{label}' FROM read_parquet('{path}')) "
                       f"TO '{csv}' (FORMAT csv, HEADER false, NULL '')")
            with cursor.copy(f"COPY tlc.yellow_trips ({names}) FROM STDIN (FORMAT csv, NULL '')") as copy, \
                    open(csv, "rb") as stream:
                while chunk := stream.read(1 << 20):
                    copy.write(chunk)
            print(f"tlc: mês {label} copiado para o PostgreSQL.", flush=True)
        zones = str(snapshot.directory / ZONES)
        db.execute(f"COPY (SELECT LocationID::INTEGER, Borough, Zone, service_zone FROM read_csv('{zones}', header=true)) "
                   f"TO '{csv}' (FORMAT csv, HEADER false, NULL '')")
        with cursor.copy("COPY tlc.taxi_zones FROM STDIN (FORMAT csv, NULL '')") as copy, open(csv, "rb") as stream:
            copy.write(stream.read())
        loaded = cursor.execute("SELECT count(*) FROM tlc.yellow_trips").fetchone()[0]
        if loaded != expected:
            raise ValueError(f"Cópia do TLC divergente: {loaded} linhas no PostgreSQL, {expected} nos Parquet.")
        cursor.execute("INSERT INTO tlc.dataset VALUES (%s, %s::jsonb)", [snapshot_id, json.dumps(snapshot.manifest)])
        pg.commit()
        pg.autocommit = True
        cursor.execute("ANALYZE tlc.yellow_trips")
        cursor.execute("ANALYZE tlc.taxi_zones")
    return dict(snapshot_id=snapshot_id, postgres="carregada", trips=loaded)
