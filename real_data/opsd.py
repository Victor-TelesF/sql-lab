"""Install a historical OPSD power market slice for three bidding zones."""

import errno
from pathlib import Path
from tempfile import TemporaryDirectory

from . import snapshots


SOURCE = "opsd"
VERSION = "2020-10-06"
ZONES = ("DE_LU", "DK_1", "DK_2")
START = "2018-12-31T23:00:00Z"
END = "2019-12-31T23:00:00Z"
PARAMETERS = dict(version=VERSION, resolution_minutes=60, zones=list(ZONES),
                  utc_start_inclusive=START, utc_end_exclusive=END)
BASE = f"https://data.open-power-system-data.org/time_series/{VERSION}"
CSV = "time_series_60min_singleindex.csv"
METADATA = "datapackage.json"
PARQUET = "hourly.parquet"
FILES = {
    CSV: (130_339_665, "6a7f2bc571314cbf9c321cc03437691cd4be95c3a6f075e60ff99e8035c704c8"),
    METADATA: (303_438, "2f4b7ae48e1352deb1991728e013fe42e742af5e81a5140d87185e470cd0ac36"),
}
METRICS = {
    "load_mw": "load_actual_entsoe_transparency",
    "solar_mw": "solar_generation_actual",
    "wind_mw": "wind_generation_actual",
    "price_eur_mwh": "price_day_ahead",
}
SCHEMA = {
    "zone": "VARCHAR",
    "utc_hour": "TIMESTAMP WITH TIME ZONE",
    "local_hour": "TIMESTAMP",
    "utc_offset_minutes": "SMALLINT",
    **dict.fromkeys(METRICS, "DECIMAL(18,4)"),
}


def configure(parser):
    parser.description = "Séries horárias OPSD de 2019 nas zonas Alemanha–Luxemburgo, DK1 e DK2."


def _check_file(file):
    name = file["name"]
    if file["url"] != f"{BASE}/{name}" or (file["bytes"], file["sha256"]) != FILES[name]:
        raise ValueError(f"O arquivo OPSD diverge da versão validada: {name}.")


def acquire(args):
    def collect(directory):
        for name in FILES:
            file = snapshots.download(directory, name, f"{BASE}/{name}")
            _check_file(file)
            yield file

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _check_source(snapshot):
    if snapshot.parameters != PARAMETERS or {file["name"] for file in snapshot.files} != FILES.keys():
        raise ValueError("Recorte ou procedência OPSD divergente.")
    for file in snapshot.files:
        _check_file(file)


def _database():
    import duckdb

    db = duckdb.connect(config=dict(threads=1, autoinstall_known_extensions=False,
                                    autoload_known_extensions=False))
    db.execute("SET TimeZone = 'UTC'")
    return db


def _parquet(snapshot):
    return snapshots.dataset_root(SOURCE) / "prepared" / snapshot.id / PARQUET


def _candidate(db, snapshot):
    raw = db.read_csv(str(snapshot.directory / CSV), header=True, delimiter=",", all_varchar=True)
    fields = ["utc_timestamp", "cet_cest_timestamp"]
    fields.extend(f"{zone}_{metric}" for zone in ZONES for metric in METRICS.values())
    if not set(fields).issubset(raw.columns):
        raise ValueError("Cabeçalho do CSV OPSD divergente.")
    raw.filter(f"utc_timestamp >= '{START}' AND utc_timestamp < '{END}'").project(
        ", ".join(fields),
    ).create("source_hours")

    queries = []
    for zone in ZONES:
        metrics = ", ".join(f"{zone}_{source}::{SCHEMA[field]} AS {field}" for field, source in METRICS.items())
        queries.append(f"""
            SELECT '{zone}' AS zone, utc_timestamp::TIMESTAMPTZ AS utc_hour,
                   left(cet_cest_timestamp, 19)::TIMESTAMP AS local_hour,
                   (substring(cet_cest_timestamp, 20, 3)::SMALLINT * 60
                    + right(cet_cest_timestamp, 2)::SMALLINT)::SMALLINT AS utc_offset_minutes,
                   {metrics}
            FROM source_hours
        """)
    db.sql(" UNION ALL ".join(queries)).create("candidate")


def _validate(db, snapshot, path):
    hours = db.read_parquet(str(path))
    if list(zip(hours.columns, map(str, hours.types))) != list(SCHEMA.items()):
        raise ValueError("Estrutura do Parquet OPSD divergente.")
    hours.create_view("opsd_hourly", replace=True)
    if db.execute("""
        (SELECT * FROM opsd_hourly EXCEPT ALL SELECT * FROM candidate)
        UNION ALL
        (SELECT * FROM candidate EXCEPT ALL SELECT * FROM opsd_hourly)
        LIMIT 1
    """).fetchone() is not None:
        raise ValueError("Dados do Parquet OPSD divergem do CSV de origem.")
    coverage = db.execute(f"""
        SELECT zone, count(*), count(DISTINCT utc_hour),
               min(utc_hour) = TIMESTAMPTZ '{START}'
                   AND max(utc_hour) = TIMESTAMPTZ '{END}' - INTERVAL '1 hour'
                   AND bool_and(coalesce(utc_hour = date_trunc('hour', utc_hour)
                       AND utc_offset_minutes IN (60, 120)
                       AND local_hour = timezone('Europe/Copenhagen', utc_hour)
                       AND local_hour = utc_hour::TIMESTAMP + utc_offset_minutes * INTERVAL '1 minute', false)),
               count(load_mw), count(solar_mw), count(wind_mw), count(price_eur_mwh),
               count(*) FILTER (WHERE load_mw IS NOT NULL AND solar_mw IS NOT NULL
                   AND wind_mw IS NOT NULL AND price_eur_mwh IS NOT NULL)
        FROM opsd_hourly GROUP BY zone ORDER BY zone
    """).fetchall()
    if [row[:4] for row in coverage] != [(zone, 8760, 8760, True) for zone in ZONES]:
        raise ValueError("Grade horária ou representação CET/CEST do recorte OPSD divergente.")
    fields = [*METRICS, "complete_hours"]
    return dict(snapshot_id=snapshot.id, rows=sum(row[1] for row in coverage),
                coverage={row[0]: dict(zip(fields, row[4:])) for row in coverage},
                parquet_bytes=path.stat().st_size, parquet_sha256=snapshots.sha256(path))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    _check_source(snapshot)
    path = _parquet(snapshot)
    releases = path.parent.parent
    releases.mkdir(parents=True, exist_ok=True)
    with _database() as db:
        _candidate(db, snapshot)
        if not path.parent.exists():
            with TemporaryDirectory(prefix=".preparing-", dir=releases) as temporary:
                staging = Path(temporary) / PARQUET
                db.table("candidate").order("zone, utc_hour").write_parquet(str(staging), compression="zstd")
                _validate(db, snapshot, staging)
                try:
                    staging.parent.rename(path.parent)
                except OSError as exc:
                    if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                        raise
        result = _validate(db, snapshot, path)
    snapshots.publish_pointer(snapshot)
    return result


def validate():
    snapshot = snapshots.current_snapshot(SOURCE, verify=True)
    _check_source(snapshot)
    with _database() as db:
        _candidate(db, snapshot)
        return _validate(db, snapshot, _parquet(snapshot))


def connect():
    """Open the offline opsd_hourly DuckDB view."""
    path = _parquet(snapshots.current_snapshot(SOURCE))
    db = _database()
    try:
        db.read_parquet(str(path)).create_view("opsd_hourly")
    except Exception:
        db.close()
        raise
    return db
