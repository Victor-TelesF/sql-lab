"""Install a bounded Gaia DR3 astrometric catalog as an offline DuckDB view."""

import csv
import errno
from itertools import chain
from math import cos, isfinite, radians, sin
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from real_data import snapshots


SOURCE = "gaia"
ENDPOINT = "https://gaia.aip.de/tap/sync"
TABLE = "gaiadr3.gaia_source"
RA, DEC, RADIUS = 56.75, 24.1167, 1.0
MAX_ROWS = 50_000
COUNT = "count.vot"
PARQUET = "sources.parquet"

# VOTable type and unit, followed by the storage type.
FIELDS = (
    ("source_id", "long", None, "BIGINT"),
    ("ref_epoch", "double", "yr", "DOUBLE"),
    ("ra", "double", "deg", "DOUBLE"),
    ("dec", "double", "deg", "DOUBLE"),
    ("ra_error", "float", "mas", "DOUBLE"),
    ("dec_error", "float", "mas", "DOUBLE"),
    ("parallax", "double", "mas", "DOUBLE"),
    ("parallax_error", "float", "mas", "DOUBLE"),
    ("pmra", "double", "mas.yr**-1", "DOUBLE"),
    ("pmra_error", "float", "mas.yr**-1", "DOUBLE"),
    ("pmdec", "double", "mas.yr**-1", "DOUBLE"),
    ("pmdec_error", "float", "mas.yr**-1", "DOUBLE"),
    ("astrometric_params_solved", "short", None, "SMALLINT"),
    ("ruwe", "float", None, "DOUBLE"),
    ("duplicated_source", "boolean", None, "BOOLEAN"),
    ("phot_g_mean_mag", "float", "mag", "DOUBLE"),
)
COLUMNS = {name: storage for name, _, _, storage in FIELDS}
REGION = f"WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{RA},{DEC},{RADIUS}))"
COUNT_QUERY = f"SELECT COUNT(*) AS source_count FROM {TABLE} {REGION}"
CATALOG_SELECT = f"SELECT {', '.join(COLUMNS)} FROM {TABLE} {REGION}"
CATALOG_QUERIES = {
    "sources-south.vot": f"{CATALOG_SELECT} AND dec < {DEC}",
    "sources-north.vot": f"{CATALOG_SELECT} AND dec >= {DEC}",
}
QUERIES = {COUNT: COUNT_QUERY, **CATALOG_QUERIES}
PARAMETERS = dict(
    release="DR3", table=TABLE, frame="ICRS", center_ra_deg=RA, center_dec_deg=DEC,
    radius_deg=RADIUS, max_rows=MAX_ROWS, format="votable", queries=QUERIES,
    license="CC BY-NC 3.0 IGO", catalog_doi="10.17876/gaia/dr.3/1",
)


def configure(parser):
    parser.description = f"Gaia DR3 · cone ICRS de {RADIUS}° com centro ({RA}°, {DEC}°)."


def _url(query):
    return f"{ENDPOINT}?" + urlencode(dict(
        REQUEST="doQuery", LANG="ADQL", FORMAT=PARAMETERS["format"], MAXREC=MAX_ROWS, QUERY=query,
    ))


def _table(path, query, fields):
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise ValueError(f"Resposta TAP inválida: {path.name}") from exc
    result = root.find("./{*}RESOURCE[@type='results']")
    if result is None:
        raise ValueError(f"Resposta TAP sem resultado: {path.name}")
    status = result.findall("./{*}INFO[@name='QUERY_STATUS']")
    if not status or any(info.get("value") != "OK" for info in status):
        raise ValueError(f"Resposta TAP incompleta ou com erro: {path.name}")
    received = result.find("./{*}INFO[@name='QUERY']")
    if received is None or received.get("value") != query:
        raise ValueError(f"Consulta TAP divergente: {path.name}")
    actual = [
        tuple(field.get(attribute) for attribute in ("name", "datatype", "unit"))
        for field in result.findall("./{*}TABLE/{*}FIELD")
    ]
    data = result.find("./{*}TABLE/{*}DATA/{*}TABLEDATA")
    if actual != fields or data is None:
        raise ValueError(f"Colunas, unidades ou formato VOTable divergentes: {path.name}")
    for row in data.findall("./{*}TR"):
        cells = tuple(cell.text for cell in row.findall("./{*}TD"))
        if len(cells) != len(fields):
            raise ValueError(f"Linha TAP com largura inválida: {path.name}")
        yield cells


def _count(directory):
    rows = list(_table(directory / COUNT, COUNT_QUERY, [("source_count", "long", None)]))
    if len(rows) != 1 or rows[0][0] is None:
        raise ValueError("Contagem TAP inválida.")
    total = int(rows[0][0])
    if not 0 < total < MAX_ROWS:
        raise ValueError(f"Contagem TAP fora do limite do recorte: {total}")
    return total


def _boolean(value):
    if value.lower() in ("true", "1", "t"):
        return True
    if value.lower() in ("false", "0", "f"):
        return False
    raise ValueError(f"Valor booleano inválido: {value}")


def _check_record(record):
    if (
        record["source_id"] is None or not 0 < record["source_id"] < 2**63
        or record["ref_epoch"] != 2016.0 or record["duplicated_source"] is None
        or any(record[key] is None for key in ("ra", "dec", "ra_error", "dec_error"))
    ):
        raise ValueError("Identificador, época, posição ou flag inválida no catálogo Gaia.")
    ra, dec = record["ra"], record["dec"]
    if not (0 <= ra < 360 and -90 <= dec <= 90):
        raise ValueError(f"Posição ICRS inválida: {record['source_id']}")
    cosine = (
        sin(radians(DEC)) * sin(radians(dec))
        + cos(radians(DEC)) * cos(radians(dec)) * cos(radians(ra - RA))
    )
    if cosine < cos(radians(RADIUS)) - 1e-12:
        raise ValueError(f"Fonte fora do cone Gaia: {record['source_id']}")
    for name, value in record.items():
        if isinstance(value, float) and (not isfinite(value) or (name.endswith("_error") and value <= 0)):
            raise ValueError(f"Medida ou incerteza inválida em {name}: {record['source_id']}")
    solution = record["astrometric_params_solved"]
    motion_fields = ("parallax", "parallax_error", "pmra", "pmra_error", "pmdec", "pmdec_error")
    if solution not in (3, 31, 95) or any(
        (record[name] is None) != (solution == 3) for name in motion_fields
    ):
        raise ValueError(f"Solução astrométrica inconsistente: {record['source_id']}")
    if record["ruwe"] is not None and (solution == 3 or record["ruwe"] <= 0):
        raise ValueError(f"RUWE inconsistente: {record['source_id']}")


def _records(directory, expected):
    converters = {"BIGINT": int, "SMALLINT": int, "DOUBLE": float, "BOOLEAN": _boolean}
    fields = [(name, kind, unit) for name, kind, unit, _ in FIELDS]
    rows = []
    identifiers = set()
    input_rows = chain.from_iterable(
        _table(directory / name, query, fields) for name, query in CATALOG_QUERIES.items()
    )
    for cells in input_rows:
        row = tuple(converters[kind](value) if value else None for kind, value in zip(COLUMNS.values(), cells))
        record = dict(zip(COLUMNS, row))
        _check_record(record)
        source_id = record["source_id"]
        if source_id in identifiers:
            raise ValueError(f"Identificador Gaia duplicado: {source_id}")
        identifiers.add(source_id)
        rows.append(row)
    if len(rows) != expected:
        raise ValueError(f"Contagem Gaia divergente: {len(rows)} linhas, {expected} esperadas.")
    return sorted(rows, key=lambda row: row[0])


def acquire(args):
    def collect(directory):
        files = [snapshots.download(directory, COUNT, _url(COUNT_QUERY))]
        total = _count(directory)
        files.extend(snapshots.download(directory, name, _url(query)) for name, query in CATALOG_QUERIES.items())
        _records(directory, total)
        return files

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _inspect(snapshot):
    if snapshot.parameters != PARAMETERS or {file["name"]: file["url"] for file in snapshot.files} != {
        name: _url(query) for name, query in QUERIES.items()
    }:
        raise ValueError("Procedência ou recorte do snapshot Gaia divergente.")
    return _records(snapshot.directory, _count(snapshot.directory))


def _database():
    import duckdb

    return duckdb.connect(config=dict(autoinstall_known_extensions=False, autoload_known_extensions=False))


def _parquet(snapshot):
    return snapshots.dataset_root(SOURCE) / "prepared" / snapshot.id / PARQUET


def _validate_parquet(path, records):
    with _database() as db:
        catalog = db.read_parquet(str(path))
        if list(zip(catalog.columns, map(str, catalog.types))) != list(COLUMNS.items()) or (
            catalog.order("source_id").fetchall() != records
        ):
            raise ValueError("Catálogo Parquet Gaia divergente do VOTable.")


def _prepare_parquet(path, records):
    release = path.parent
    release.parent.mkdir(parents=True, exist_ok=True)
    if not release.exists():
        with TemporaryDirectory(prefix=".preparing-", dir=release.parent) as temporary:
            staged = Path(temporary) / PARQUET
            csv_path = staged.with_suffix(".csv")
            with csv_path.open("w", encoding="ascii", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(COLUMNS)
                writer.writerows(records)
            with _database() as db:
                catalog = db.read_csv(str(csv_path), columns=COLUMNS, header=True, delimiter=",")
                catalog.order("source_id").write_parquet(str(staged), compression="zstd")
            csv_path.unlink()
            _validate_parquet(staged, records)
            try:
                staged.parent.rename(release)
            except OSError as exc:
                if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                    raise
    _validate_parquet(path, records)


def connect():
    """Open the published Gaia DR3 catalog as the DuckDB view gaia_sources."""
    path = _parquet(snapshots.current_snapshot(SOURCE))
    db = _database()
    try:
        db.read_parquet(str(path)).create_view("gaia_sources")
    except Exception:
        db.close()
        raise
    return db


def _summary(snapshot, path, records):
    return dict(
        snapshot_id=snapshot.id, sources=len(records),
        parquet_bytes=path.stat().st_size, parquet_sha256=snapshots.sha256(path),
    )


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    records = _inspect(snapshot)
    path = _parquet(snapshot)
    _prepare_parquet(path, records)
    summary = _summary(snapshot, path, records)
    snapshots.publish_pointer(snapshot)
    return summary


def validate():
    snapshot = snapshots.current_snapshot(SOURCE, verify=True)
    records = _inspect(snapshot)
    path = _parquet(snapshot)
    _validate_parquet(path, records)
    return _summary(snapshot, path, records)
