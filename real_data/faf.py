"""Install the FAF6.0 regional flows touching Detroit in 2022."""

import errno
from pathlib import Path
from shutil import copyfileobj
from sys import version_info
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from . import snapshots


SOURCE = "faf"
REGION = "261"
PARAMETERS = dict(product="FAF6.0 Regional", base_year=2022, domestic_endpoint=REGION,
                  selection="dms_orig OR dms_dest")
ARCHIVE = "FAF6.0.zip"
CSV = "FAF6.0.csv"
PARQUET = "flows.parquet"
FILES = {
    ARCHIVE: (
        "https://rosap.ntl.bts.gov/view/dot/92758/dot_92758_DS2.zip",
        20_861_180, "5322ca3ac1b1fd07d522bc00382a90c47261f80a3af52a4f6bcfbc7a6a503e29",
    ),
    "FAF6-user-guide.pdf": (
        "https://faf.ornl.gov/faf6/data/FAF6%20User%20Guide.pdf",
        319_526, "5eff1c921f56f5f130848834164ba107a5e50af121178f99bf2f4346b591d706",
    ),
}
SCHEMA = {
    "fr_orig": "VARCHAR",
    "dms_orig": "VARCHAR",
    "dms_dest": "VARCHAR",
    "fr_dest": "VARCHAR",
    "fr_inmode": "UTINYINT",
    "dms_mode": "UTINYINT",
    "fr_outmode": "UTINYINT",
    "sctg2": "VARCHAR",
    "trade_type": "UTINYINT",
    "tons_2022": "DECIMAL(18,6)",
    "value_2022": "DECIMAL(18,6)",
}
KEY = ", ".join(list(SCHEMA)[:9])
TRADE_ROWS = [(1, 12_678), (2, 26_074), (3, 24_042)]
USER_AGENT = f"Python-urllib/{version_info.major}.{version_info.minor}"


def configure(parser):
    parser.description = "Fluxos FAF6.0 de 2022 com origem ou destino doméstico na região de Detroit."


def _check_file(file):
    if (file["url"], file["bytes"], file["sha256"]) != FILES[file["name"]]:
        raise ValueError(f"O arquivo FAF6.0 diverge do piloto: {file['name']}.")


def acquire(args):
    def collect(directory):
        for name, (url, _, _) in FILES.items():
            file = snapshots.download(directory, name, url, user_agent=USER_AGENT)
            _check_file(file)
            yield file

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _check_source(snapshot):
    if snapshot.parameters != PARAMETERS or {file["name"] for file in snapshot.files} != FILES.keys():
        raise ValueError("Recorte ou procedência FAF6.0 divergente.")
    for file in snapshot.files:
        _check_file(file)


def _database():
    import duckdb

    return duckdb.connect(config=dict(threads=1, autoinstall_known_extensions=False,
                                      autoload_known_extensions=False))


def _parquet(snapshot):
    return snapshots.dataset_root(SOURCE) / "prepared" / snapshot.id / PARQUET


def _candidate(db, snapshot):
    with TemporaryDirectory(prefix="sql-lab-faf-") as temporary:
        csv_path = Path(temporary) / CSV
        with ZipFile(snapshot.directory / ARCHIVE) as archive, archive.open(CSV) as source:
            with csv_path.open("wb") as target:
                copyfileobj(source, target, length=1024 ** 2)
        raw = db.read_csv(str(csv_path), header=True, delimiter=",", all_varchar=True)
        if raw.columns != list(SCHEMA):
            raise ValueError("Cabeçalho do CSV FAF6.0 divergente.")
        projection = ", ".join(f"{field}::{dtype} AS {field}" for field, dtype in SCHEMA.items())
        raw.filter(f"dms_orig = '{REGION}' OR dms_dest = '{REGION}'").project(projection).create("candidate")


def _validate(db, snapshot, path):
    flows = db.read_parquet(str(path))
    if list(zip(flows.columns, map(str, flows.types))) != list(SCHEMA.items()):
        raise ValueError("Estrutura do Parquet FAF6.0 divergente.")
    flows.create_view("faf_flows", replace=True)
    if db.execute("""
        (SELECT * FROM faf_flows EXCEPT ALL SELECT * FROM candidate)
        UNION ALL
        (SELECT * FROM candidate EXCEPT ALL SELECT * FROM faf_flows)
        LIMIT 1
    """).fetchall():
        raise ValueError("Fluxos do Parquet FAF6.0 divergem do CSV de origem.")

    trade_rows = db.sql("SELECT trade_type, count(*) FROM faf_flows GROUP BY 1 ORDER BY 1").fetchall()
    [(rows, keys, pairs, commodities, modes)] = db.execute(f"""
        SELECT count(*), count(DISTINCT ({KEY})), count(DISTINCT (dms_orig, dms_dest)),
               count(DISTINCT sctg2), count(DISTINCT dms_mode)
        FROM faf_flows
    """).fetchall()
    if trade_rows != TRADE_ROWS or rows != keys:
        raise ValueError("Contagem, chave ou cobertura do recorte FAF6.0 divergente.")
    return dict(snapshot_id=snapshot.id, rows=rows, trade_rows=dict(trade_rows), pairs=pairs,
                commodities=commodities, domestic_modes=modes,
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
                staging = Path(temporary)
                db.table("candidate").order(KEY).write_parquet(str(staging / PARQUET), compression="zstd")
                _validate(db, snapshot, staging / PARQUET)
                try:
                    staging.rename(path.parent)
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
    """Open the offline faf_flows DuckDB view."""
    path = _parquet(snapshots.current_snapshot(SOURCE))
    db = _database()
    try:
        db.read_parquet(str(path)).create_view("faf_flows")
    except Exception:
        db.close()
        raise
    return db
