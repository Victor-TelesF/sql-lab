"""Install a bounded Brazilian GHCN-Daily station panel in PostgreSQL."""

from calendar import monthrange
from collections import Counter
from datetime import date
from decimal import Decimal

from . import postgres, snapshots


SOURCE = "ghcn"
BASE = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/"
STATIONS = ("BR00E3-0520", "BR037041370", "BR038983570", "BRM00082193", "BRM00083208", "BRM00083827")
START_YEAR = 1991
END_YEAR = 2020
ELEMENTS = ("PRCP", "TMAX", "TMIN")
PARAMETERS = dict(stations=list(STATIONS), start=f"{START_YEAR}-01-01", end=f"{END_YEAR}-12-31",
                  elements=list(ELEMENTS), format="dly")
FILES = ("ghcnd-stations.txt", "ghcnd-inventory.txt", "ghcnd-countries.txt", "ghcnd-version.txt",
         "readme.txt", "readme-by_station.txt", *(f"all/{station}.dly" for station in STATIONS),
         *(f"by_station/{station}.csv.gz" for station in STATIONS))
COLUMNS = ("station_id", "observed_on", "element", "value_tenths",
           "measurement_flag", "quality_flag", "source_flag")
STATION_COLUMNS = ("station_id", "name", "latitude", "longitude", "elevation_m", "wmo_id")
STRUCTURE = f"""
DO $$
DECLARE
    from_view boolean;
BEGIN
    SELECT EXISTS (SELECT FROM pg_class WHERE oid=to_regclass('ghcn.stations') AND relkind='v')
    INTO from_view;
    IF from_view THEN
        DROP VIEW ghcn.stations;
    END IF;
    CREATE TABLE IF NOT EXISTS ghcn.stations (
        station_id text PRIMARY KEY CHECK (station_id <> ''),
        name text NOT NULL CHECK (name <> ''),
        latitude numeric NOT NULL CHECK (latitude BETWEEN -90 AND 90),
        longitude numeric NOT NULL CHECK (longitude BETWEEN -180 AND 180),
        elevation_m numeric,
        wmo_id text
    );
    IF from_view THEN
        INSERT INTO ghcn.stations
        SELECT s.* FROM ghcn.dataset d
        CROSS JOIN LATERAL jsonb_to_recordset(d.manifest->'statistics'->'station_metadata')
        AS s(station_id text, name text, latitude numeric, longitude numeric, elevation_m numeric, wmo_id text)
        WHERE d.singleton;
        ALTER TABLE ghcn.observations ADD FOREIGN KEY (station_id) REFERENCES ghcn.stations;
        UPDATE ghcn.dataset SET manifest = manifest #- '{{statistics,station_metadata}}' WHERE singleton;
    END IF;
END $$;
CREATE TABLE IF NOT EXISTS ghcn.observations (
    station_id text NOT NULL REFERENCES ghcn.stations,
    observed_on date NOT NULL CHECK (observed_on BETWEEN '{PARAMETERS["start"]}' AND '{PARAMETERS["end"]}'),
    element text NOT NULL CHECK (element IN ('PRCP', 'TMAX', 'TMIN')),
    value_tenths integer CHECK (value_tenths <> -9999),
    measurement_flag varchar(1),
    quality_flag varchar(1),
    source_flag varchar(1),
    PRIMARY KEY (station_id, observed_on, element)
);
CREATE OR REPLACE VIEW ghcn.daily AS
SELECT *, value_tenths / 10.0 AS value,
       CASE WHEN element = 'PRCP' THEN 'mm' ELSE '°C' END AS unit
FROM ghcn.observations;
"""


def configure(parser):
    parser.description = "Seis estações brasileiras, 1991–2020, PRCP, TMAX e TMIN."


def acquire(args):
    def collect(directory):
        for name in FILES:
            yield snapshots.download(directory, name, BASE + name)

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _station_metadata(directory, stations=STATIONS):
    metadata = {}
    with (directory / "ghcnd-stations.txt").open(encoding="utf-8") as stream:
        for line in stream:
            station = line[:11]
            if station not in stations:
                continue
            if station in metadata or len(line.rstrip("\r\n")) != 85:
                raise ValueError(f"Metadado inválido ou duplicado: {station}.")
            latitude, longitude, elevation = map(Decimal, (line[12:20], line[21:30], line[31:37]))
            name = line[41:71].strip()
            if not name or not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                raise ValueError(f"Nome ou coordenada inválida: {station}.")
            metadata[station] = dict(
                station_id=station, name=name, latitude=str(latitude), longitude=str(longitude),
                elevation_m=None if elevation == Decimal("-999.9") else str(elevation),
                wmo_id=line[80:85].strip() or None,
            )
    if metadata.keys() != set(stations):
        raise ValueError("Há estações do recorte ausentes no cadastro da NOAA.")
    return [metadata[station] for station in stations]


def _check_inventory(directory):
    series = set()
    with (directory / "ghcnd-inventory.txt").open(encoding="ascii") as stream:
        for line in stream:
            station, element = line[:11], line[31:35]
            if station in STATIONS and element in ELEMENTS:
                first, last = int(line[36:40]), int(line[41:45])
                if (station, element) in series or first > START_YEAR or last < END_YEAR:
                    raise ValueError(f"Inventário incompatível com o recorte: {station} {element}.")
                series.add((station, element))
    if len(series) != len(STATIONS) * len(ELEMENTS):
        raise ValueError("Inventário incompleto para o recorte brasileiro.")


def _station_rows(directory, station, start=START_YEAR, end=END_YEAR):
    months = set()
    with (directory / "all" / f"{station}.dly").open(encoding="ascii") as stream:
        for record in stream:
            line = record.rstrip("\r\n")
            if len(line) != 269 or line[:11] != station:
                raise ValueError(f"Registro diário inválido: {station}.")
            year, month, element = int(line[11:15]), int(line[15:17]), line[17:21]
            if not start <= year <= end or element not in ELEMENTS:
                continue
            key = (year, month, element)
            if key in months:
                raise ValueError(f"Mês repetido: {station} {key}.")
            months.add(key)
            days = monthrange(year, month)[1]
            for day in range(1, days + 1):
                offset = 21 + 8 * (day - 1)
                raw = int(line[offset:offset + 5])
                flags = [flag.strip() or None for flag in line[offset + 5:offset + 8]]
                yield (station, date(year, month, day), element, None if raw == -9999 else raw, *flags)


def _candidate(snapshot):
    if snapshot.parameters != PARAMETERS or {f["name"]: f["url"] for f in snapshot.files} != {
        name: BASE + name for name in FILES
    }:
        raise ValueError("Parâmetros ou arquivos divergentes do recorte GHCN-Daily.")
    metadata = _station_metadata(snapshot.directory)
    _check_inventory(snapshot.directory)
    rows = [row for station in STATIONS for row in _station_rows(snapshot.directory, station)]
    usable = Counter((s, e) for s, _, e, v, _, q, _ in rows if v is not None and q is None)
    if len(usable) != len(STATIONS) * len(ELEMENTS):
        raise ValueError("Há séries sem observações utilizáveis no recorte GHCN-Daily.")
    statistics = dict(
        rows=len(rows), stations=len(metadata),
        measured=sum(row[3] is not None for row in rows),
        flagged=sum(row[5] is not None for row in rows),
        usable=sum(usable.values()),
    )
    stations = [tuple(station[column] for column in STATION_COLUMNS) for station in metadata]
    return {"stations": (STATION_COLUMNS, stations), "observations": (COLUMNS, rows)}, statistics


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    tables, statistics = _candidate(snapshot)
    return postgres.publish_tables(SOURCE, STRUCTURE, tables, snapshot, statistics)


def validate():
    manifest = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True)
    tables, statistics = _candidate(snapshot)
    if manifest != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("Manifesto PostgreSQL divergente do snapshot GHCN-Daily.")
    postgres.verify_tables(SOURCE, tables)
    return dict(snapshot_id=snapshot.id, **statistics)
