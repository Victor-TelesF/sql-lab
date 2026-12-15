"""Build a self-contained DuckDB study file from the published Parquet sources.

DataGrip and other clients outside WSL cannot follow the Linux paths that the
per-source views use, so the catalog copies each current Parquet into a table
of its own. The file is rebuilt atomically and records where each table came
from in ``lab_catalog``. Sources without a published snapshot are skipped.
"""

from datetime import UTC, datetime
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from real_data import snapshots


# Oldest DuckDB storage the file must stay readable by. DataGrip downloads its
# own JDBC driver, which can lag behind the DuckDB used to build the file.
STORAGE_VERSION = "v1.1.0"

# Table name used in the dictionaries, source and published Parquet file.
TABLES = (
    ("bts_flights", "bts", "flights.parquet"),
    ("cms_general_payments", "cms", "general-payments.parquet"),
    ("faf_flows", "faf", "flows.parquet"),
    ("gaia_sources", "gaia", "sources.parquet"),
    ("opsd_hourly", "opsd", "hourly.parquet"),
    ("ris_updates", "ris", "updates.parquet"),
    ("sdss_catalog", "sdss", "catalog.parquet"),
)


def default_path():
    return snapshots.dataset_root("lab.duckdb")


def _published(source, parquet):
    pointer = snapshots.dataset_root(source) / "current"
    if not pointer.is_file():
        return None, "sem snapshot publicado"
    snapshot = snapshots.current_snapshot(source)
    path = snapshots.dataset_root(source) / "prepared" / snapshot.id / parquet
    if not path.is_file():
        return None, f"snapshot {snapshot.id[:12]} sem Parquet preparado"
    return (snapshot, path), None


def build(path=None):
    import duckdb

    target = Path(path) if path else default_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, prefix=".lab-", suffix=".duckdb", delete=False) as file:
        staging = Path(file.name)
    staging.unlink()
    built_at = datetime.now(UTC).replace(microsecond=0)
    tables, skipped = {}, {}
    try:
        with duckdb.connect(str(staging), config=dict(
            autoinstall_known_extensions=False, autoload_known_extensions=False,
            storage_compatibility_version=STORAGE_VERSION,
        )) as db:
            db.execute("SET TimeZone = 'UTC'")
            db.execute("""
                CREATE TABLE lab_catalog (
                    table_name VARCHAR PRIMARY KEY, source VARCHAR NOT NULL,
                    snapshot_id VARCHAR NOT NULL, parquet_file VARCHAR NOT NULL,
                    parquet_bytes BIGINT NOT NULL, parquet_sha256 VARCHAR NOT NULL,
                    rows BIGINT NOT NULL, built_at TIMESTAMPTZ NOT NULL)
            """)
            for table, source, parquet in TABLES:
                published, reason = _published(source, parquet)
                if published is None:
                    skipped[table] = reason
                    continue
                snapshot, parquet_path = published
                db.execute(f'CREATE TABLE "{table}" AS SELECT * FROM read_parquet(?)', [str(parquet_path)])
                copied, expected = db.execute(
                    f'SELECT (SELECT count(*) FROM "{table}"), (SELECT count(*) FROM read_parquet(?))',
                    [str(parquet_path)],
                ).fetchone()
                if copied != expected:
                    raise ValueError(f"{table}: {copied} linhas copiadas de {expected}.")
                db.execute("INSERT INTO lab_catalog VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
                    table, source, snapshot.id, parquet, parquet_path.stat().st_size,
                    snapshots.sha256(parquet_path), copied, built_at,
                ])
                tables[table] = copied
            db.execute("CHECKPOINT")
        os.replace(staging, target)
    finally:
        staging.unlink(missing_ok=True)
        Path(f"{staging}.wal").unlink(missing_ok=True)
    return dict(path=str(target), bytes=target.stat().st_size, tables=tables, skipped=skipped)
