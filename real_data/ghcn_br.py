"""Install every Brazilian GHCN-Daily station with PRCP, TMAX or TMIN in a period, in schema ghcn_br."""

from calendar import monthrange
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal

from . import postgres, snapshots


SOURCE = "ghcn_br"
BASE = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/"
COUNTRY = "BR"
ELEMENTS = ("PRCP", "TMAX", "TMIN")
METADATA = ("ghcnd-stations.txt", "ghcnd-inventory.txt", "ghcnd-countries.txt", "ghcnd-version.txt",
            "readme.txt", "readme-by_station.txt")
COLUMNS = ("station_id", "observed_on", "element", "value_tenths",
           "measurement_flag", "quality_flag", "source_flag")
STATION_COLUMNS = ("station_id", "name", "latitude", "longitude", "elevation_m", "wmo_id")
STRUCTURE = """
CREATE TABLE IF NOT EXISTS ghcn_br.stations (
    station_id text PRIMARY KEY CHECK (station_id <> ''),
    name text NOT NULL CHECK (name <> ''),
    latitude numeric NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude numeric NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    elevation_m numeric,
    wmo_id text
);
CREATE TABLE IF NOT EXISTS ghcn_br.observations (
    station_id text NOT NULL REFERENCES ghcn_br.stations,
    observed_on date NOT NULL,
    element text NOT NULL CHECK (element IN ('PRCP', 'TMAX', 'TMIN')),
    value_tenths integer CHECK (value_tenths <> -9999),
    measurement_flag varchar(1),
    quality_flag varchar(1),
    source_flag varchar(1),
    PRIMARY KEY (station_id, observed_on, element)
);
CREATE OR REPLACE VIEW ghcn_br.daily AS
SELECT *, value_tenths / 10.0 AS value,
       CASE WHEN element = 'PRCP' THEN 'mm' ELSE '°C' END AS unit
FROM ghcn_br.observations;
"""


def configure(parser):
    parser.description = "Todas as estações brasileiras do GHCN-Daily com PRCP, TMAX ou TMIN no período."
    parser.add_argument("--start-year", type=int, default=1991)
    parser.add_argument("--end-year", type=int, default=2020)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)


def _parameters(start, end):
    if not 1800 <= start <= end <= 2100:
        raise ValueError("Período inválido.")
    return dict(country=COUNTRY, start=f"{start}-01-01", end=f"{end}-12-31",
                elements=list(ELEMENTS), format="dly", selection="inventory-overlap")


def _years(parameters):
    return int(parameters["start"][:4]), int(parameters["end"][:4])


def _selected(directory, start, end):
    """Stations of the country with at least one of the elements recorded inside the period."""
    chosen = set()
    with (directory / "ghcnd-inventory.txt").open(encoding="ascii") as stream:
        for line in stream:
            if line[:2] == COUNTRY and line[31:35] in ELEMENTS and int(line[36:40]) <= end and int(line[41:45]) >= start:
                chosen.add(line[:11])
    if not chosen:
        raise ValueError("Nenhuma estação atende ao período.")
    return sorted(chosen)


def _names(stations):
    return {*METADATA, *(f"all/{station}.dly" for station in stations)}


def acquire(args):
    parameters = _parameters(args.start_year, args.end_year)

    def collect(directory):
        for name in METADATA:
            yield snapshots.download(directory, name, BASE + name)
        stations = _selected(directory, args.start_year, args.end_year)
        print(f"{len(stations)} estações selecionadas", flush=True)

        def download(station):
            name = f"all/{station}.dly"
            return snapshots.download(directory, name, BASE + name)

        with ThreadPoolExecutor(max_workers=args.workers) as workers:
            yield from workers.map(download, stations)

    return snapshots.acquire(SOURCE, parameters, collect)


def _expected_series(directory, stations, start, end):
    members, series = set(stations), set()
    with (directory / "ghcnd-inventory.txt").open(encoding="ascii") as stream:
        for line in stream:
            station, element = line[:11], line[31:35]
            if station in members and element in ELEMENTS and int(line[36:40]) <= end and int(line[41:45]) >= start:
                series.add((station, element))
    return series


def _station_metadata(directory, stations):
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


def _station_rows(directory, station, start, end):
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
    parameters = snapshot.parameters
    start, end = _years(parameters)
    if parameters != _parameters(start, end):
        raise ValueError("Parâmetros divergentes do recorte GHCN-Daily brasileiro.")
    stations = _selected(snapshot.directory, start, end)
    files = {file["name"]: file["url"] for file in snapshot.files}
    if files != {name: BASE + name for name in _names(stations)}:
        raise ValueError("Os arquivos do manifesto divergem das estações elegíveis no inventário.")
    metadata = _station_metadata(snapshot.directory, stations)
    expected = _expected_series(snapshot.directory, stations, start, end)
    rows = []
    for station in stations:
        rows.extend(_station_rows(snapshot.directory, station, start, end))
    measured = Counter((s, e) for s, _, e, v, _, _, _ in rows if v is not None)
    # The inventory only gives the first and last year of a series, so a series can have no value inside the period.
    empty = expected - set(measured)
    extra = set(measured) - expected
    if extra:
        raise ValueError(f"Medições fora do inventário: {sorted(extra)[:5]}")
    statistics = dict(
        rows=len(rows), stations=len(metadata), series=len(expected), empty_series=len(empty),
        measured=sum(measured.values()),
        flagged=sum(row[5] is not None for row in rows),
        usable=sum(row[3] is not None and row[5] is None for row in rows),
    )
    station_rows = [tuple(station[column] for column in STATION_COLUMNS) for station in metadata]
    return {"stations": (STATION_COLUMNS, station_rows), "observations": (COLUMNS, rows)}, statistics


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    tables, statistics = _candidate(snapshot)
    return postgres.publish_tables(SOURCE, STRUCTURE, tables, snapshot, statistics)


def validate():
    manifest = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True)
    tables, statistics = _candidate(snapshot)
    if manifest != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("Manifesto PostgreSQL divergente do snapshot GHCN-Daily brasileiro.")
    postgres.verify_tables(SOURCE, tables)
    return dict(snapshot_id=snapshot.id, **statistics)
