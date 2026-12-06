"""Core Argo profiles indexed locally with their native NetCDF files."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import UTC, datetime
import gzip
import re

from . import postgres, snapshots


SOURCE = "argo"
GDAC = "https://data-argo.ifremer.fr"
INDEX = "ar_index_global_prof.txt.gz"
PROFILE_NAME = re.compile(r"[RD](\d+)_(\d+)(D?)\.nc")
FILE_COLUMNS = ("netcdf_file", "dac", "wmo")
PROFILE_COLUMNS = (
    "cycle", "direction", "profile_index", "observed_at", "latitude", "longitude",
    "data_mode", "position_qc", "time_qc", "pressure_levels", "temperature_levels", "salinity_levels",
    "adjusted_pressure_levels", "netcdf_file", "source_profile", "source_updated_at",
)
# Measured variables in the order of LEVEL_COLUMNS after the three key columns. Quality flags are text.
LEVEL_VARIABLES = (
    "PRES", "PRES_QC", "PRES_ADJUSTED", "PRES_ADJUSTED_QC", "PRES_ADJUSTED_ERROR",
    "TEMP", "TEMP_QC", "TEMP_ADJUSTED", "TEMP_ADJUSTED_QC", "TEMP_ADJUSTED_ERROR",
    "PSAL", "PSAL_QC", "PSAL_ADJUSTED", "PSAL_ADJUSTED_QC", "PSAL_ADJUSTED_ERROR",
)
LEVEL_COLUMNS = ("netcdf_file", "profile_index", "level_index", *(name.lower() for name in LEVEL_VARIABLES))
STRUCTURE = """
CREATE TABLE IF NOT EXISTS argo.profile_files (
    netcdf_file text PRIMARY KEY CHECK (netcdf_file <> ''),
    dac text NOT NULL CHECK (dac <> ''),
    wmo text NOT NULL CHECK (wmo <> ''),
    UNIQUE (dac, wmo)
);
CREATE TABLE IF NOT EXISTS argo.profiles (
    cycle integer NOT NULL,
    direction text NOT NULL CHECK (direction IN ('A', 'D')),
    profile_index integer NOT NULL CHECK (profile_index >= 0),
    observed_at timestamptz NOT NULL,
    latitude double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    data_mode text CHECK (data_mode IN ('R', 'A', 'D')),
    position_qc text,
    time_qc text,
    pressure_levels integer NOT NULL CHECK (pressure_levels >= 0),
    temperature_levels integer NOT NULL CHECK (temperature_levels BETWEEN 0 AND pressure_levels),
    salinity_levels integer NOT NULL CHECK (salinity_levels BETWEEN 0 AND pressure_levels),
    adjusted_pressure_levels integer NOT NULL CHECK (adjusted_pressure_levels >= 0),
    netcdf_file text NOT NULL REFERENCES argo.profile_files,
    source_profile text NOT NULL,
    source_updated_at timestamptz NOT NULL,
    PRIMARY KEY (netcdf_file, profile_index)
);
CREATE TABLE IF NOT EXISTS argo.levels (
    netcdf_file text NOT NULL,
    profile_index integer NOT NULL,
    level_index integer NOT NULL CHECK (level_index >= 0),
    pres real, pres_qc text CHECK (pres_qc ~ '^[0-9]$'),
    pres_adjusted real, pres_adjusted_qc text CHECK (pres_adjusted_qc ~ '^[0-9]$'), pres_adjusted_error real,
    temp real, temp_qc text CHECK (temp_qc ~ '^[0-9]$'),
    temp_adjusted real, temp_adjusted_qc text CHECK (temp_adjusted_qc ~ '^[0-9]$'), temp_adjusted_error real,
    psal real, psal_qc text CHECK (psal_qc ~ '^[0-9]$'),
    psal_adjusted real, psal_adjusted_qc text CHECK (psal_adjusted_qc ~ '^[0-9]$'), psal_adjusted_error real,
    PRIMARY KEY (netcdf_file, profile_index, level_index),
    FOREIGN KEY (netcdf_file, profile_index) REFERENCES argo.profiles (netcdf_file, profile_index),
    CHECK (num_nonnulls(pres, pres_adjusted, pres_adjusted_error, temp, temp_adjusted, temp_adjusted_error,
                        psal, psal_adjusted, psal_adjusted_error) > 0)
);
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_attribute WHERE attrelid='argo.profiles'::regclass
               AND attname='dac' AND NOT attisdropped) THEN
        INSERT INTO argo.profile_files
        SELECT DISTINCT netcdf_file, dac, wmo FROM argo.profiles;
        ALTER TABLE argo.profiles
            ADD FOREIGN KEY (netcdf_file) REFERENCES argo.profile_files,
            DROP COLUMN dac,
            DROP COLUMN wmo;
    END IF;
END $$;
"""


def configure(parser):
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--bounds", type=float, nargs=4, metavar=("S", "N", "W", "E"),
                        default=(-45, -15, -50, 10))


def _selected(index, parameters):
    south, north, west, east = parameters["bounds"]
    year = str(parameters["year"])
    floats = defaultdict(dict)
    with gzip.open(index, "rt", encoding="utf-8") as stream:
        for record in csv.DictReader(line for line in stream if not line.startswith("#")):
            if not record["date"].startswith(year) or not record["latitude"] or not record["longitude"]:
                continue
            if not (south <= float(record["latitude"]) <= north and west <= float(record["longitude"]) <= east):
                continue
            dac, wmo, directory, name = record["file"].split("/")
            match = PROFILE_NAME.fullmatch(name)
            if not match or match[1] != wmo or directory != "profiles" or not re.fullmatch("[a-z0-9]+", dac):
                raise ValueError(f"Nome de perfil Core Argo inesperado: {record['file']}")
            cycle = int(match[2])
            direction = "D" if match[3] else "A"
            key = cycle, direction
            if key in floats[dac, wmo]:
                raise ValueError(f"Identidade duplicada no índice: {dac}/{wmo}/{cycle}/{direction}")
            floats[dac, wmo][key] = record
    if not floats:
        raise ValueError("O índice não contém perfis no recorte.")
    return floats


def _file(dac, wmo):
    return f"dac/{dac}/{wmo}/{wmo}_prof.nc"


def _argo_date(value):
    return datetime.strptime(value, "%Y%m%d%H%M%S").replace(tzinfo=UTC)


def _text(value):
    import numpy as np

    if np.ma.is_masked(value):
        return None
    if not isinstance(value, bytes):
        value = value.item()
    return value.decode("ascii").strip("\x00 ") or None


def _profiles(path, dac, wmo, selected, parameters):
    import numpy as np
    from netCDF4 import Dataset, num2date

    south, north, west, east = parameters["bounds"]
    found = set()
    with Dataset(path) as nc:
        cycle, direction, times, latitudes, longitudes = (
            nc[key][:] for key in ("CYCLE_NUMBER", "DIRECTION", "JULD", "LATITUDE", "LONGITUDE")
        )
        observed = num2date(times, nc["JULD"].units, getattr(nc["JULD"], "calendar", "standard"),
                            only_use_cftime_datetimes=False)
        for i, (number, heading) in enumerate(zip(cycle, direction, strict=True)):
            if np.ma.is_masked(number):
                continue
            key = int(number), _text(heading)
            if key not in selected:
                continue
            if np.ma.is_masked(observed[i]) or np.ma.is_masked(latitudes[i]) or np.ma.is_masked(longitudes[i]):
                continue
            timestamp = observed[i].replace(tzinfo=UTC)
            latitude, longitude = float(latitudes[i]), float(longitudes[i])
            if timestamp.year != parameters["year"] or not (south <= latitude <= north and west <= longitude <= east):
                continue
            observed_wmo = b"".join(nc["PLATFORM_NUMBER"][i].compressed()).decode("ascii").strip()
            if observed_wmo != wmo:
                raise ValueError(f"Identificador de flutuador inválido em {path.name}[{i}].")
            record = selected[key]
            if (abs((timestamp - _argo_date(record["date"])).total_seconds()) <= 1
                    and abs(latitude - float(record["latitude"])) <= 0.002
                    and abs(longitude - float(record["longitude"])) <= 0.002):
                found.add(key)
            pressure = ~np.ma.getmaskarray(nc["PRES"][i])
            temperature = pressure & ~np.ma.getmaskarray(nc["TEMP"][i])
            salinity = pressure & ~np.ma.getmaskarray(nc["PSAL"][i])
            yield (key[0], key[1], i, timestamp.isoformat(), latitude, longitude,
                   _text(nc["DATA_MODE"][i]), _text(nc["POSITION_QC"][i]), _text(nc["JULD_QC"][i]),
                   int(pressure.sum()), int(temperature.sum()), int(salinity.sum()),
                   int(nc["PRES_ADJUSTED"][i].count()), _file(dac, wmo), record["file"],
                   _argo_date(record["date_update"]).isoformat())
    if missing := (set(selected) - found):
        raise ValueError(f"Perfis do índice ausentes no NetCDF de {wmo}: {sorted(missing)[:8]}")


def _levels(path, relative, indexes):
    """Yield one row per level of the given profiles that has at least one measured value.

    Arrays are read unmasked: only the declared fill value marks a missing number, and a blank flag is
    missing. netCDF4's automatic mask would also hide values outside valid_min/valid_max, which are real
    measurements whose quality is carried by the *_QC variables.
    """
    import numpy as np
    from netCDF4 import Dataset

    with Dataset(path) as nc:
        nc.set_auto_maskandscale(False)
        for i in indexes:
            columns, present = [], None
            for name in LEVEL_VARIABLES:
                values = nc[name][i]
                if name.endswith("_QC"):
                    flags = [bytes(flag).decode("ascii", "ignore").strip("\x00 ") or None for flag in values]
                    columns.append(flags)
                else:
                    values = np.asarray(values, dtype=np.float32)
                    valid = values != np.float32(nc[name]._FillValue)
                    present = valid if present is None else present | valid
                    columns.append([str(v) if ok else None for v, ok in zip(values, valid, strict=True)])
            for level in np.flatnonzero(present):
                yield (relative, i, int(level), *(column[level] for column in columns))


def acquire(args):
    south, north, west, east = args.bounds
    if not (1990 <= args.year <= 9998 and -90 <= south < north <= 90 and -180 <= west < east <= 180):
        raise ValueError("Ano ou limites geográficos inválidos.")
    parameters = dict(year=args.year, bounds=list(args.bounds), product="core")

    def collect(directory):
        yield snapshots.download(directory, INDEX, f"{GDAC}/{INDEX}")
        floats = _selected(directory / INDEX, parameters)
        keys = sorted(floats)

        def download_float(key):
            name = _file(*key)
            return snapshots.download(directory, name, f"{GDAC}/{name}")

        first = download_float(keys[0])
        list(_profiles(directory / first["name"], *keys[0], floats[keys[0]], parameters))
        yield first
        with ThreadPoolExecutor(max_workers=6) as workers:
            yield from workers.map(download_float, keys[1:])

    return snapshots.acquire(SOURCE, parameters, collect)


def _rows(snapshot):
    selected = _selected(snapshot.directory / INDEX, snapshot.parameters)
    if set(file["name"] for file in snapshot.files) != {INDEX, *(_file(*key) for key in selected)}:
        raise ValueError("Os NetCDF do manifesto divergem dos flutuadores elegíveis no índice.")
    files, rows, levels = [], [], []
    for (dac, wmo), selection in sorted(selected.items()):
        name = _file(dac, wmo)
        files.append((name, dac, wmo))
        found = list(_profiles(snapshot.directory / name, dac, wmo, selection, snapshot.parameters))
        rows.extend(found)
        levels.extend(_levels(snapshot.directory / name, name, sorted(row[PROFILE_COLUMNS.index("profile_index")] for row in found)))
    tables = {"profile_files": (FILE_COLUMNS, files), "profiles": (PROFILE_COLUMNS, rows),
              "levels": (LEVEL_COLUMNS, levels)}
    statistics = dict(index_profiles=sum(map(len, selected.values())), profile_rows=len(rows),
                      floats=len(files),
                      pressure_levels=sum(row[PROFILE_COLUMNS.index("pressure_levels")] for row in rows),
                      levels=len(levels))
    return tables, statistics


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    tables, statistics = _rows(snapshot)
    return postgres.publish_tables(SOURCE, STRUCTURE, tables, snapshot, statistics)


def validate():
    manifest = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True)
    tables, statistics = _rows(snapshot)
    if statistics != manifest["statistics"]:
        raise ValueError("A cobertura Argo diverge do manifesto publicado.")
    postgres.verify_tables(SOURCE, tables)
    return dict(snapshot_id=snapshot.id, **statistics)


def profile_file(snapshot_id, relative_path):
    """Resolve a file recorded in the PostgreSQL profile catalog."""
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id)
    if not relative_path.endswith(".nc") or relative_path not in {file["name"] for file in snapshot.files}:
        raise ValueError("O NetCDF solicitado não pertence ao snapshot.")
    return snapshot.directory / relative_path
