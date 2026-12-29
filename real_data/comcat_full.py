"""USGS preferred earthquake observations of every magnitude, 2010–2024, in schema comcat_full."""

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import UTC, date, datetime, time, timedelta
from urllib.parse import urlencode

from . import postgres, snapshots


SOURCE = "comcat_full"
API = "https://earthquake.usgs.gov/fdsnws/event/1"
FIELDS = {
    "time": "origin_at", "latitude": "latitude", "longitude": "longitude", "depth": "depth_km",
    "mag": "magnitude", "magType": "magnitude_type", "nst": "station_count",
    "gap": "azimuth_gap_deg", "dmin": "nearest_station_deg", "rms": "residual_rms_s",
    "net": "network", "id": "event_id", "updated": "updated_at", "place": "place",
    "type": "event_type", "horizontalError": "horizontal_error_km", "depthError": "depth_error_km",
    "magError": "magnitude_error", "magNst": "magnitude_station_count", "status": "status",
    "locationSource": "location_source", "magSource": "magnitude_source",
}
REQUEST_LIMIT = 20_000
STRUCTURE = """
CREATE TABLE IF NOT EXISTS comcat_full.events (
    event_id text PRIMARY KEY CHECK (event_id <> ''),
    origin_at timestamptz NOT NULL,
    latitude double precision CHECK (latitude BETWEEN -90 AND 90),
    longitude double precision CHECK (longitude BETWEEN -180 AND 180),
    depth_km double precision,
    magnitude numeric,
    magnitude_type text,
    station_count integer,
    azimuth_gap_deg double precision,
    nearest_station_deg double precision,
    residual_rms_s double precision,
    network text,
    updated_at timestamptz NOT NULL,
    place text,
    event_type text NOT NULL CHECK (event_type = 'earthquake'),
    horizontal_error_km double precision,
    depth_error_km double precision,
    magnitude_error double precision,
    magnitude_station_count integer,
    status text,
    location_source text,
    magnitude_source text
);
CREATE INDEX IF NOT EXISTS comcat_full_events_origin_idx ON comcat_full.events (origin_at);
"""


def configure(parser):
    parser.description = "Adquire os sismos de todas as magnitudes, inclusive sem magnitude informada."
    parser.add_argument("--start", type=date.fromisoformat, default=date(2010, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2025, 1, 1), help="Data UTC final exclusiva.")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=3)


def _months(start, end):
    while start < end:
        following = min(end, (start.replace(day=1) + timedelta(days=32)).replace(day=1))
        yield start, following
        start = following


def _download_window(directory, start, end):
    """Download [start, end) in as many files as the API limit requires, with the count that it reports."""
    last_ms = datetime.combine(end, time(), UTC) - timedelta(milliseconds=1)
    query = urlencode(dict(eventtype="earthquake", starttime=start.isoformat(), endtime=last_ms.isoformat()))
    count = int(snapshots.response_text(f"{API}/count?{query}"))
    if count > REQUEST_LIMIT:
        if (end - start).days <= 1:
            raise ValueError(f"A janela de {start} excede o limite diário da API.")
        midpoint = start + timedelta(days=(end - start).days // 2)
        return _download_window(directory, start, midpoint) + _download_window(directory, midpoint, end)
    if not count:
        raise ValueError(f"Janela sem eventos: {start}.")
    entry = snapshots.download(
        directory, f"{start}_{end}.csv", f"{API}/query?{query}&format=csv&orderby=time-asc",
        start=start.isoformat(), end=end.isoformat(), expected_rows=count,
    )
    print(f"{start} a {end}: {count} eventos", flush=True)
    return [entry]


def _parameters(start, end):
    if not start < end:
        raise ValueError("Período inválido.")
    return dict(start=start.isoformat(), end=end.isoformat(), minimum_magnitude=None, event_type="earthquake")


def acquire(args):
    def collect(directory):
        with ThreadPoolExecutor(max_workers=args.workers) as workers:
            for entries in workers.map(lambda dates: _download_window(directory, *dates), _months(args.start, args.end)):
                yield from entries

    return snapshots.acquire(SOURCE, _parameters(args.start, args.end), collect)


def _rows(snapshot):
    current = snapshot.parameters["start"]
    seen, result = set(), []
    for file in snapshot.files:
        if file["start"] != current or file["start"] >= file["end"]:
            raise ValueError("As janelas adquiridas devem ser contínuas e disjuntas.")
        current = file["end"]
        with (snapshot.directory / file["name"]).open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != list(FIELDS):
                raise ValueError(f"Esquema de origem desconhecido: {file['name']}")
            before = len(result)
            for row in reader:
                if (not row["id"] or row["id"] in seen or row["type"] != "earthquake"
                        or not file["start"] <= row["time"][:10] < file["end"]
                        or not row["time"].endswith("Z") or not row["updated"].endswith("Z")):
                    raise ValueError(f"Evento inválido, repetido ou fora do recorte: {row['id']}")
                seen.add(row["id"])
                result.append(tuple(row[field] or None for field in FIELDS))
        if len(result) - before != file["expected_rows"]:
            raise ValueError(f"Contagem divergente para {file['name']}: "
                             f"{len(result) - before} de {file['expected_rows']}.")
    if current != snapshot.parameters["end"]:
        raise ValueError("As janelas adquiridas não cobrem o fim solicitado.")
    return result


def _statistics(snapshot, rows):
    magnitude = list(FIELDS).index("mag")
    return dict(event_rows=len(rows), without_magnitude=sum(row[magnitude] is None for row in rows),
                time_windows=len(snapshot.files))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    rows = _rows(snapshot)
    return postgres.publish(SOURCE, "events", STRUCTURE, FIELDS.values(), rows, snapshot, _statistics(snapshot, rows))


def validate():
    manifest = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True)
    rows = _rows(snapshot)
    if manifest != dict(snapshot.manifest, statistics=_statistics(snapshot, rows)):
        raise ValueError("O manifesto publicado diverge do snapshot local.")
    postgres.verify_rows(SOURCE, "events", FIELDS.values(), rows)
    return dict(snapshot_id=snapshot.id, **manifest["statistics"])
