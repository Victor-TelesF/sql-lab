"""USGS preferred earthquake observations for an explicit UTC window."""

import csv
from datetime import UTC, date, datetime, time, timedelta
from urllib.parse import urlencode

from . import postgres, snapshots


SOURCE = "comcat"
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
STRUCTURE = """
CREATE TABLE IF NOT EXISTS comcat.events (
    event_id text PRIMARY KEY CHECK (event_id <> ''),
    origin_at timestamptz NOT NULL,
    latitude double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    depth_km double precision,
    magnitude numeric NOT NULL,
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
CREATE INDEX IF NOT EXISTS comcat_events_origin_idx ON comcat.events (origin_at);
"""


def configure(parser):
    parser.add_argument("--start", type=date.fromisoformat, default=date(2020, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2025, 1, 1), help="Data UTC final exclusiva.")
    parser.add_argument("--min-magnitude", type=float, default=4.5)
    parser.add_argument("--bounds", type=float, nargs=4, metavar=("S", "N", "W", "E"),
                        default=(-90, 90, -180, 180))


def acquire(args):
    south, north, west, east = args.bounds
    if not (args.start < args.end and -2 <= args.min_magnitude <= 10
            and -90 <= south < north <= 90 and -180 <= west < east <= 180):
        raise ValueError("Período, magnitude ou limites geográficos inválidos.")
    parameters = dict(start=args.start.isoformat(), end=args.end.isoformat(),
                      minimum_magnitude=args.min_magnitude, bounds=list(args.bounds))
    filters = dict(eventtype="earthquake", minmagnitude=args.min_magnitude, minlatitude=south,
                   maxlatitude=north, minlongitude=west, maxlongitude=east)

    def collect(directory):
        def window(start, end):
            last_ms = datetime.combine(end, time(), UTC) - timedelta(milliseconds=1)
            query = urlencode(dict(filters, starttime=start.isoformat(), endtime=last_ms.isoformat()))
            count = int(snapshots.response_text(f"{API}/count?{query}"))
            if count > 20000:
                if (end - start).days <= 1:
                    raise ValueError(f"A janela de {start} excede o limite diário da API.")
                midpoint = start + timedelta(days=(end - start).days // 2)
                yield from window(start, midpoint)
                yield from window(midpoint, end)
            elif count:
                yield snapshots.download(
                    directory, f"{start}_{end}.csv", f"{API}/query?{query}&format=csv&orderby=time-asc",
                    start=start.isoformat(), end=end.isoformat(), expected_rows=count,
                )
            else:
                # Keep the evidence of empty intervals in the same snapshot.
                name = f"{start}_{end}.csv"
                path = directory / name
                path.write_text(",".join(FIELDS) + "\n", encoding="ascii")
                yield dict(name=name, url=f"{API}/count?{query}", sha256=snapshots.sha256(path),
                           bytes=path.stat().st_size, start=start.isoformat(), end=end.isoformat(),
                           expected_rows=0)

        start = args.start
        while start < args.end:
            end = min(args.end, date(start.year + 1, 1, 1))
            yield from window(start, end)
            start = end

    return snapshots.acquire(SOURCE, parameters, collect)


def _rows(snapshot):
    current = snapshot.parameters["start"]
    south, north, west, east = snapshot.parameters["bounds"]
    seen = set()
    result = []
    for file in snapshot.files:
        if file["start"] != current or file["start"] >= file["end"]:
            raise ValueError("As janelas adquiridas devem ser contínuas e disjuntas.")
        current = file["end"]
        with (snapshot.directory / file["name"]).open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != list(FIELDS):
                raise ValueError(f"Esquema de origem desconhecido: {file['name']}")
            count = 0
            for row in reader:
                origin = datetime.fromisoformat(row["time"])
                updated = datetime.fromisoformat(row["updated"])
                if (not row["id"] or row["id"] in seen or row["type"] != "earthquake"
                        or origin.utcoffset() != timedelta(0) or updated.utcoffset() != timedelta(0)
                        or not file["start"] <= origin.date().isoformat() < file["end"]
                        or not updated >= origin
                        or not float(row["mag"]) >= snapshot.parameters["minimum_magnitude"]
                        or not south <= float(row["latitude"]) <= north
                        or not west <= float(row["longitude"]) <= east):
                    raise ValueError(f"Evento inválido ou fora do recorte: {row['id']}")
                seen.add(row["id"])
                result.append(tuple(row[field] or None for field in FIELDS))
                count += 1
        if count != file["expected_rows"]:
            raise ValueError(f"Contagem divergente para {file['name']}: {count} de {file['expected_rows']}.")
    if current != snapshot.parameters["end"]:
        raise ValueError("As janelas adquiridas não cobrem o fim solicitado.")
    return result


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    rows = _rows(snapshot)
    statistics = dict(event_rows=len(rows), time_windows=len(snapshot.files))
    return postgres.publish(SOURCE, "events", STRUCTURE, FIELDS.values(), rows, snapshot, statistics)


def validate():
    manifest = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True)
    rows = _rows(snapshot)
    if len(rows) != manifest["statistics"]["event_rows"]:
        raise ValueError("A contagem dos CSVs diverge do manifesto publicado.")
    postgres.verify_rows(SOURCE, "events", FIELDS.values(), rows)
    return dict(snapshot_id=snapshot.id, **manifest["statistics"])
