"""A five-minute RIPE RIS update file from the São Paulo collector."""

import csv
import errno
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from . import snapshots


SOURCE = "ris"
MRT = "updates.20240101.0005.gz"
URL = f"https://data.ris.ripe.net/rrc15/2024.01/{MRT}"
PARAMETERS = dict(collector="rrc15", product="updates", start_utc="2024-01-01T00:05:00Z",
                  end_exclusive_utc="2024-01-01T00:10:00Z")
MRT_SHA256 = "3ab92e5df12d23480036a0d6080307d8ad0c9f81b2d047d65756af5409a97868"
# Sorted, newline-delimited route elements from the independent bgpdump pilot.
EVENTS_SHA256 = "ced7c7a5975537afc61385f00f4ff45a0a1aecdf799da5aff3b67deb2b4d6dbf"
PARQUET = "updates.parquet"
FIELDS = {"event_type": "VARCHAR", "peer_ip": "VARCHAR", "peer_asn": "UINTEGER",
          "prefix": "VARCHAR", "as_path": "VARCHAR"}
SCHEMA = {"observed_at": "TIMESTAMP", **FIELDS}


def configure(parser):
    parser.description = "RRC15, 1 de janeiro de 2024, das 00h05 às 00h10 UTC."


def acquire(args):
    def collect(directory):
        source = snapshots.download(directory, MRT, URL)
        if source["sha256"] != MRT_SHA256:
            raise ValueError("O arquivo do RIPE diverge do piloto aceito.")
        return [source]

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _check_source(snapshot):
    if snapshot.parameters != PARAMETERS or [
        (f["name"], f["url"], f["sha256"]) for f in snapshot.files
    ] != [(MRT, URL, MRT_SHA256)]:
        raise ValueError("Recorte ou procedência MRT divergente.")


def _database():
    import duckdb

    return duckdb.connect(config=dict(threads=1, autoinstall_known_extensions=False,
                                      autoload_known_extensions=False))


def _parquet(snapshot):
    return snapshots.dataset_root(SOURCE) / "prepared" / snapshot.id / PARQUET


def _write(snapshot, directory):
    from pybgpkit_parser import Parser, ROUTE_FIELDS

    table = directory / "updates.csv"
    parser = Parser(str(snapshot.directory / MRT))
    with table.open("w", encoding="ascii", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["unix_seconds", *FIELDS])
        for ts, kind, peer, asn, prefix, path in parser.iter_tuples(ROUTE_FIELDS):
            if not ts.is_integer():
                raise ValueError("Precisão temporal inesperada no MRT.")
            writer.writerow((int(ts), kind, peer, asn, prefix, path))

    with _database() as db:
        raw = db.read_csv(str(table), columns={"unix_seconds": "BIGINT", **FIELDS}, header=True,
                          delimiter=",", quotechar='"', escapechar='"')
        events = raw.project("make_timestamp(unix_seconds * 1000000) AS observed_at, * EXCLUDE (unix_seconds)")
        events.order("ALL").write_parquet(str(directory / PARQUET), compression="zstd")
    table.unlink()


def _validate(snapshot, path):
    with _database() as db:
        events = db.read_parquet(str(path))
        if list(zip(events.columns, map(str, events.types))) != list(SCHEMA.items()):
            raise ValueError("Estrutura do Parquet RIS divergente.")
        events.create_view("ris_updates")
        result = db.execute("""
            SELECT epoch(observed_at)::BIGINT || '|' || event_type || '|' || peer_ip || '|' ||
                   peer_asn || '|' || prefix || '|' || coalesce(as_path, '') AS line
            FROM ris_updates ORDER BY line
        """)
        digest = hashlib.sha256()
        while rows := result.fetchmany(8192):
            for line, in rows:
                if line is None:
                    raise ValueError("Evento RIS incompleto.")
                digest.update((line + "\n").encode("ascii"))
        if digest.hexdigest() != EVENTS_SHA256:
            raise ValueError("Eventos do Parquet RIS divergem da decodificação independente.")
        announcements, withdrawals, with_paths = db.execute("""
            SELECT count(*) FILTER (WHERE event_type='A'), count(*) FILTER (WHERE event_type='W'),
                   count(as_path) FROM ris_updates
        """).fetchone()
        if with_paths != announcements or db.execute("""
            SELECT count(*) FROM ris_updates WHERE observed_at <> date_trunc('second', observed_at)
               OR (event_type='W' AND as_path IS NOT NULL) OR (event_type='A' AND as_path IS NULL)
        """).fetchone()[0]:
            raise ValueError("Precisão temporal ou disponibilidade de caminhos divergente.")
    return dict(snapshot_id=snapshot.id, announcements=announcements, withdrawals=withdrawals,
                parquet_bytes=path.stat().st_size, parquet_sha256=snapshots.sha256(path))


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
    """Open the offline ris_updates DuckDB view."""
    path = _parquet(snapshots.current_snapshot(SOURCE))
    db = _database()
    try:
        db.read_parquet(str(path)).create_view("ris_updates")
    except Exception:
        db.close()
        raise
    return db
