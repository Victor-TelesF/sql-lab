"""Two daily BOSS observations of SDSS DR19 plate 015166."""

from concurrent.futures import ThreadPoolExecutor
import errno
import hashlib
from itertools import islice
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import NamedTuple

from . import snapshots


SOURCE = "sdss"
RELEASE = "DR19"
PIPELINE = "v6_1_3"
FIELD = 15166
NIGHTS = (59250, 59251)
BASE = f"https://dr19.sdss.org/sas/dr19/spectro/boss/redux/{PIPELINE}"
CATALOG_INDEX = f"redux_{PIPELINE}_{FIELD:06d}_{PIPELINE}.sha1sum"
PARAMETERS = dict(release=RELEASE, pipeline=PIPELINE, field=FIELD, mjds=list(NIGHTS),
                  coadd="daily", sample="paired_by_catalogid_4_per_class_and_4_warning_changes")
FIT_FIELDS = ("FIELD", "MJD", "CATALOGID", "SDSS_ID", "TARGET_INDEX", "OBJTYPE",
              "CLASS", "Z", "Z_ERR", "ZWARNING", "SN_MEDIAN_ALL")
SCHEMA = """
    field INTEGER, mjd INTEGER, catalog_id BIGINT, sdss_id BIGINT, target_index INTEGER,
    objtype VARCHAR, class VARCHAR, z DOUBLE, z_err DOUBLE, zwarning BIGINT,
    sn_median_all DOUBLE, fiber_ra DOUBLE, fiber_dec DOUBLE,
    wavemin DOUBLE, wavemax DOUBLE, spectrum_file VARCHAR
"""
PARQUET = "catalog.parquet"


class CatalogRow(NamedTuple):
    field: int
    mjd: int
    catalog_id: int
    sdss_id: int
    target_index: int
    objtype: str
    classification: str
    z: float
    z_err: float
    zwarning: int
    sn_median_all: float
    fiber_ra: float
    fiber_dec: float
    wavemin: float
    wavemax: float


def configure(parser):
    parser.description = "DR19 BOSS diário, placa 015166 nas noites 59250 e 59251 (MJD)."


def _catalog_name(mjd):
    return f"spZbest-{FIELD:06d}-{mjd}.fits"


def _spectrum_name(mjd, catalog_id):
    return f"spectra/{mjd}/spec-{FIELD:06d}-{mjd}-{catalog_id}.fits"


def _spectrum_index(mjd):
    return f"spectra/{mjd}/spectra_lite_{FIELD:06d}_{mjd}.sha1sum"


def _url(name):
    if name.startswith("spectra/"):
        return f"{BASE}/spectra/lite/{FIELD:06d}/{name.removeprefix('spectra/')}"
    return f"{BASE}/{FIELD:06d}/{PIPELINE}/{name}"


def _fits():
    try:
        from astropy.io import fits
    except ImportError as exc:
        raise ValueError("Instale o extra sdss para ler os FITS.") from exc
    return fits


def _official_hashes(directory, name):
    hashes = {}
    for line in (directory / name).read_text(encoding="ascii").splitlines():
        digest, filename = line.split()
        if not re.fullmatch(r"[0-9a-f]{40}", digest) or filename in hashes:
            raise ValueError(f"Índice de checksums inválido: {name}")
        hashes[filename] = digest
    return hashes


def _check_official(directory, name, hashes):
    path = directory / name
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha1").hexdigest()
    if digest != hashes.get(path.name):
        raise ValueError(f"Arquivo divergente do SHA-1 publicado pelo SDSS: {name}")


def _values(row, names):
    return tuple(value.strip() if isinstance(value, str) else value.item()
                 for value in (row[name] for name in names))


def _catalogs(directory):
    catalogs = {}
    hashes = _official_hashes(directory, CATALOG_INDEX)
    for mjd in NIGHTS:
        name = _catalog_name(mjd)
        _check_official(directory, name, hashes)
        with _fits().open(directory / name) as hdus:
            hdus.verify("exception")
            rows = {}
            for record in hdus[1].data:
                row = CatalogRow(*_values(record, (*FIT_FIELDS, "FIBER_RA", "FIBER_DEC", "WAVEMIN", "WAVEMAX")))
                if ((row.field, row.mjd) != (FIELD, mjd) or row.catalog_id <= 0 or row.sdss_id <= 0
                        or row.catalog_id in rows or _values(record, ("RUN2D", "RUN1D")) != (PIPELINE, PIPELINE)):
                    raise ValueError(f"Metadados inválidos ou chave duplicada em {name}.")
                rows[row.catalog_id] = row
        if not rows:
            raise ValueError(f"Catálogo vazio: {name}")
        catalogs[mjd] = rows
    return catalogs


def _selection(catalogs):
    before, after = (catalogs[mjd] for mjd in NIGHTS)
    # Keep both coadds for each selected target and exclude sky/background and standards.
    pairs = sorted(before.keys() & after.keys())
    groups = {kind: [] for kind in ("GALAXY", "QSO", "STAR")}
    warning_changes = []
    for catalog_id in pairs:
        first, second = before[catalog_id], after[catalog_id]
        if first.sdss_id != second.sdss_id:
            raise ValueError(f"SDSS_ID divergente entre noites: {catalog_id}")
        if first.objtype != "QSO" or second.objtype != "QSO":
            continue
        if first.classification == second.classification and first.zwarning == second.zwarning == 0:
            if first.classification in groups:
                groups[first.classification].append(catalog_id)
        elif (first.zwarning == 0) != (second.zwarning == 0):
            warning_changes.append(catalog_id)
    strata = (*groups.values(), warning_changes)
    if any(len(group) < 4 for group in strata):
        raise ValueError("O catálogo não oferece os pares previstos para a amostra.")
    return {catalog_id for group in strata for catalog_id in islice(group, 4)}


def acquire(args):
    def collect(directory):
        names = [CATALOG_INDEX, *(_catalog_name(mjd) for mjd in NIGHTS),
                 *(_spectrum_index(mjd) for mjd in NIGHTS)]
        with ThreadPoolExecutor(max_workers=4) as workers:
            def download(name):
                return snapshots.download(directory, name, _url(name))

            yield from workers.map(download, names)
            selected = _selection(_catalogs(directory))
            names = [_spectrum_name(mjd, catalog_id) for mjd in NIGHTS for catalog_id in sorted(selected)]
            yield from workers.map(download, names)

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _check_spectrum(path, expected):
    import numpy as np

    with _fits().open(path) as hdus:
        hdus.verify("exception")
        header = hdus[0].header
        coadd, metadata = hdus["COADD"], hdus["SPALL"].data
        if (len(metadata) != 1 or _values(metadata[0], FIT_FIELDS) != expected[:len(FIT_FIELDS)]
                or header["RUN2D"] != PIPELINE or header["OBSERVAT"] != "APO" or not header["VACUUM"]):
            raise ValueError(f"Espectro divergente do catálogo ou da versão esperada: {path.name}")
        if (coadd.columns["FLUX"].unit, coadd.columns["LOGLAM"].unit) != (
            "10^-17 ergs/s/cm^2/Angs", "log10(Angs)",
        ):
            raise ValueError(f"Unidades espectrais divergentes: {path.name}")
        wave, flux, ivar, model, mask = (coadd.data[key] for key in ("LOGLAM", "FLUX", "IVAR", "MODEL", "OR_MASK"))
        usable = ivar > 0
        if (len(wave) < 2 or not np.isfinite(wave).all() or not (np.diff(wave) > 0).all()
                or not np.isfinite(ivar).all() or (ivar < 0).any() or not usable.any()
                or not np.isfinite(flux[usable]).all() or not np.isfinite(model[usable]).all()):
            raise ValueError(f"Grade ou amostras espectrais inválidas: {path.name}")
        return len(wave), int((~usable).sum()), int((mask != 0).sum()), float(wave[0]), float(wave[-1])


def _inspect(snapshot):
    if snapshot.parameters != PARAMETERS:
        raise ValueError("Parâmetros divergentes do recorte SDSS.")
    directory = snapshot.directory
    catalogs = _catalogs(directory)
    selected = _selection(catalogs)
    expected = {CATALOG_INDEX, *(_catalog_name(mjd) for mjd in NIGHTS), *(_spectrum_index(mjd) for mjd in NIGHTS),
                *(_spectrum_name(mjd, catalog_id) for mjd in NIGHTS for catalog_id in selected)}
    if {file["name"] for file in snapshot.files} != expected or any(
        file["url"] != _url(file["name"]) for file in snapshot.files
    ):
        raise ValueError("Inventário ou procedência divergente no manifesto SDSS.")

    records = []
    spectra = []
    for mjd, catalog in catalogs.items():
        hashes = _official_hashes(directory, _spectrum_index(mjd))
        for catalog_id, values in sorted(catalog.items()):
            name = None
            if catalog_id in selected:
                name = _spectrum_name(mjd, catalog_id)
                _check_official(directory, name, hashes)
                spectra.append(_check_spectrum(directory / name, values))
            records.append((*values, name))

    pixels, zero_ivar, masked, low, high = zip(*spectra)
    statistics = dict(snapshot_id=snapshot.id, rows=len(records), spectra=len(spectra), paired_targets=len(selected),
                      pixels=sum(pixels), zero_ivar=sum(zero_ivar), flagged_pixels=sum(masked),
                      wavelength_min_angstrom=10 ** min(low), wavelength_max_angstrom=10 ** max(high),
                      download_bytes=sum(file["bytes"] for file in snapshot.files))
    return records, statistics


def _database():
    import duckdb

    return duckdb.connect(config=dict(autoinstall_known_extensions=False, autoload_known_extensions=False))


def _parquet(snapshot):
    return snapshots.dataset_root(SOURCE) / "prepared" / snapshot.id / PARQUET


def _validate_parquet(path, records):
    with _database() as db:
        actual = db.read_parquet(str(path)).order("mjd, catalog_id").fetchall()
    if actual != records:
        raise ValueError("Catálogo Parquet divergente das linhas FITS.")


def _prepare_parquet(path, records):
    release = path.parent
    release.parent.mkdir(parents=True, exist_ok=True)
    if not release.exists():
        with TemporaryDirectory(prefix=".preparing-", dir=release.parent) as temporary:
            staged = Path(temporary) / PARQUET
            with _database() as db:
                db.execute(f"CREATE TABLE catalog ({SCHEMA})")
                db.executemany(f"INSERT INTO catalog VALUES ({', '.join('?' for _ in records[0])})", records)
                db.table("catalog").order("mjd, catalog_id").write_parquet(str(staged), compression="zstd")
            _validate_parquet(staged, records)
            try:
                staged.parent.rename(release)
            except OSError as exc:
                if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                    raise
    _validate_parquet(path, records)


def connect():
    """Open the published local catalog as the DuckDB view sdss_catalog."""
    path = _parquet(snapshots.current_snapshot(SOURCE))
    db = _database()
    try:
        db.read_parquet(str(path)).create_view("sdss_catalog")
    except Exception:
        db.close()
        raise
    return db


def spectrum_file(name):
    """Resolve a spectrum_file value from the catalog to its local FITS path."""
    snapshot = snapshots.current_snapshot(SOURCE)
    if not isinstance(name, str) or not name.startswith("spectra/") or not any(
        name == file["name"] and name.endswith(".fits") for file in snapshot.files
    ):
        raise ValueError(f"Espectro ausente do recorte: {name}")
    return snapshot.directory / name


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    records, statistics = _inspect(snapshot)
    path = _parquet(snapshot)
    _prepare_parquet(path, records)
    snapshots.publish_pointer(snapshot)
    return dict(statistics, parquet_bytes=path.stat().st_size, parquet_sha256=snapshots.sha256(path))


def validate():
    snapshot = snapshots.current_snapshot(SOURCE, verify=True)
    records, statistics = _inspect(snapshot)
    path = _parquet(snapshot)
    _validate_parquet(path, records)
    return dict(statistics, parquet_bytes=path.stat().st_size, parquet_sha256=snapshots.sha256(path))
