"""NASA Exoplanet Archive composite parameters for confirmed planets."""

from collections import Counter
import csv
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from . import postgres, snapshots


SOURCE = "exoplanets"
API = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
TABLE = "pscomppars"
FIELDS = {
    "pl_name": "planet_name",
    "hostname": "host_name",
    "disc_year": "discovery_year",
    "discoverymethod": "discovery_method",
    "disc_facility": "discovery_facility",
    "sy_pnum": "catalog_planet_count",
    "sy_dist": "distance_pc",
    "sy_dist_reflink": "distance_reference",
    "pl_orbper": "orbital_period_days",
    "pl_orbper_reflink": "orbital_period_reference",
    "pl_rade": "radius_earth",
    "pl_rade_reflink": "radius_reference",
}
HOST_COLUMNS = ("host_name", "catalog_planet_count", "distance_pc", "distance_reference")
PLANET_COLUMNS = tuple(column for column in FIELDS.values() if column not in HOST_COLUMNS[1:])
STRUCTURE = """
CREATE TABLE IF NOT EXISTS exoplanets.hosts (
    host_name text PRIMARY KEY CHECK (host_name <> ''),
    catalog_planet_count integer NOT NULL CHECK (catalog_planet_count > 0),
    distance_pc numeric CHECK (distance_pc > 0 AND distance_pc < 'Infinity'::numeric),
    distance_reference text
);
CREATE TABLE IF NOT EXISTS exoplanets.planets (
    planet_name text PRIMARY KEY CHECK (planet_name <> ''),
    host_name text NOT NULL REFERENCES exoplanets.hosts,
    discovery_year integer NOT NULL CHECK (discovery_year BETWEEN 1 AND 9999),
    discovery_method text NOT NULL CHECK (discovery_method <> ''),
    discovery_facility text,
    orbital_period_days numeric CHECK (orbital_period_days > 0 AND orbital_period_days < 'Infinity'::numeric),
    orbital_period_reference text,
    radius_earth numeric CHECK (radius_earth > 0 AND radius_earth < 'Infinity'::numeric),
    radius_reference text
);
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_attribute WHERE attrelid='exoplanets.planets'::regclass
               AND attname='catalog_planet_count' AND NOT attisdropped) THEN
        INSERT INTO exoplanets.hosts
        SELECT DISTINCT host_name, catalog_planet_count, distance_pc, distance_reference
        FROM exoplanets.planets;
        ALTER TABLE exoplanets.planets
            ADD FOREIGN KEY (host_name) REFERENCES exoplanets.hosts,
            DROP CONSTRAINT planets_host_name_check,
            DROP COLUMN catalog_planet_count,
            DROP COLUMN distance_pc,
            DROP COLUMN distance_reference;
    END IF;
END $$;
"""


def configure(parser):
    parser.add_argument("--first-year", type=int, default=2015, help="Primeiro ano de descoberta, inclusive.")
    parser.add_argument("--last-year", type=int, default=2024, help="Último ano de descoberta, inclusive.")


def acquire(args):
    if not 1 <= args.first_year <= args.last_year <= 9999:
        raise ValueError("Intervalo de anos de descoberta inválido.")
    parameters = dict(table=TABLE, first_year=args.first_year, last_year=args.last_year)
    selection = f"FROM {TABLE} WHERE disc_year BETWEEN {args.first_year} AND {args.last_year}"

    def collect(directory):
        coverage = f"SELECT disc_year, COUNT(*) AS planet_count {selection} GROUP BY disc_year ORDER BY disc_year"
        planets = f"SELECT {','.join(FIELDS)} {selection} ORDER BY pl_name"
        for name, adql in (("coverage.csv", coverage), ("planets.csv", planets)):
            url = f"{API}?{urlencode(dict(query=adql, format='csv'))}"
            yield snapshots.download(directory, name, url)

    return snapshots.acquire(SOURCE, parameters, collect)


def _read_csv(path, fields):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            if next(reader, None) != list(fields):
                raise ValueError(f"Colunas de origem inesperadas: {path.name}")
            for row in reader:
                if len(row) != len(fields):
                    raise ValueError(f"Número de colunas inválido: {path.name}:{reader.line_num}")
                yield row
        except csv.Error as exc:
            raise ValueError(f"CSV inválido: {path.name}:{reader.line_num}") from exc


def _read(snapshot):
    if {file["name"] for file in snapshot.files} != {"coverage.csv", "planets.csv"}:
        raise ValueError("O snapshot deve conter os planetas e a cobertura por ano.")
    first = snapshot.parameters["first_year"]
    last = snapshot.parameters["last_year"]
    coverage = {}
    for year_value, count_value in _read_csv(snapshot.directory / "coverage.csv", ("disc_year", "planet_count")):
        year, count = int(year_value), int(count_value)
        if year in coverage or not first <= year <= last or count < 1:
            raise ValueError("Contagem anual inválida no TAP.")
        coverage[year] = count

    planets = []
    names = set()
    hosts = {}
    observed = Counter()
    for row in _read_csv(snapshot.directory / "planets.csv", FIELDS):
        name, host, year_value = row[:3]
        if name in names:
            raise ValueError(f"Planeta duplicado: {name}")
        names.add(name)
        observed[int(year_value)] += 1
        values = dict(zip(FIELDS.values(), (value or None for value in row), strict=True))
        if distance := values["distance_pc"]:
            try:
                values["distance_pc"] = Decimal(distance)
            except InvalidOperation as exc:
                raise ValueError(f"Distância inválida para {name}") from exc
        host_data = tuple(values[column] for column in HOST_COLUMNS)
        if hosts.setdefault(host, host_data) != host_data:
            raise ValueError(f"Atributos divergentes do hospedeiro: {host}")
        planets.append(tuple(values[column] for column in PLANET_COLUMNS))
    if not planets or observed != coverage:
        raise ValueError("Os planetas devolvidos divergem da contagem anual do TAP.")
    tables = {"hosts": (HOST_COLUMNS, list(hosts.values())), "planets": (PLANET_COLUMNS, planets)}
    return tables, dict(planet_rows=len(planets), host_count=len(hosts), discovery_years=len(coverage))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    tables, statistics = _read(snapshot)
    return postgres.publish_tables(SOURCE, STRUCTURE, tables, snapshot, statistics)


def validate():
    publication = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, publication["snapshot_id"], verify=True)
    tables, statistics = _read(snapshot)
    if publication != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("O manifesto publicado diverge do snapshot local.")
    postgres.verify_tables(SOURCE, tables)
    return dict(snapshot_id=snapshot.id, **statistics)
