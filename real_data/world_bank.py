"""World Development Indicators for six Latin American economies, 2000–2024."""

from datetime import date
from decimal import Decimal
from itertools import product
import json

from . import postgres, snapshots


SOURCE = "world_bank"
API = "https://api.worldbank.org/v2"
SOURCE_ID = "2"
COUNTRIES = ("ARG", "BRA", "CHL", "COL", "MEX", "PER")
INDICATORS = ("SP.POP.TOTL", "SP.DYN.LE00.IN", "NY.GDP.PCAP.KD")
FIRST_YEAR = 2000
LAST_YEAR = 2024
YEARS = range(FIRST_YEAR, LAST_YEAR + 1)
PER_PAGE = 500
DATASET = "World Development Indicators"
GLOSSARY = "https://databank.worldbank.org/metadataglossary/world-development-indicators/series"
PARAMETERS = dict(
    source_id=SOURCE_ID,
    countries=list(COUNTRIES),
    indicators=list(INDICATORS),
    first_year=FIRST_YEAR,
    last_year=LAST_YEAR,
    per_page=PER_PAGE,
    attribution=f"The World Bank: {DATASET}: see sourceOrganization in each indicator metadata file.",
    adaptation="Selection of six countries, three series and 2000–2024, reshaped as annual observations.",
    license="https://creativecommons.org/licenses/by/4.0/",
    terms="https://www.worldbank.org/ext/en/legal/terms-conditions/datasets",
)
COLUMNS = ("country_code", "indicator_code", "year", "value")
STRUCTURE = """
CREATE TABLE IF NOT EXISTS world_bank.observations (
    country_code text NOT NULL CHECK (country_code ~ '^[A-Z]{3}$'),
    indicator_code text NOT NULL CHECK (indicator_code <> ''),
    year integer NOT NULL CHECK (year BETWEEN 2000 AND 2024),
    value numeric NOT NULL CHECK (value > 0 AND value < 'Infinity'::numeric),
    PRIMARY KEY (country_code, indicator_code, year)
);
"""


def configure(parser):
    parser.description = "Adquire o painel WDI de seis economias latino-americanas de 2000 a 2024."


def _data_url(indicators, format_name):
    countries = ";".join(COUNTRIES)
    selection = ";".join(indicators)
    return (f"{API}/country/{countries}/indicator/{selection}?source={SOURCE_ID}"
            f"&date={FIRST_YEAR}:{LAST_YEAR}&per_page={PER_PAGE}&format={format_name}")


def acquire(_args):
    def collect(directory):
        yield snapshots.download(directory, "source.json", f"{API}/sources/{SOURCE_ID}?format=json")
        for code in INDICATORS:
            yield snapshots.download(directory, f"data/{code}.json", _data_url([code], "json"))
            yield snapshots.download(directory, f"metadata/{code}.json",
                                     f"{API}/indicator/{code}?source={SOURCE_ID}&format=json",
                                     glossary=f"{GLOSSARY}/{code}")
        yield snapshots.download(directory, "observations.xml", _data_url(INDICATORS, "xml"))

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _page(directory, name, total):
    payload = json.loads((directory / name).read_text(encoding="utf-8"), parse_float=Decimal)
    if not isinstance(payload, list) or len(payload) != 2:
        raise ValueError(f"Resposta inesperada da API WDI: {name}")
    header, records = payload
    if (not isinstance(header, dict) or not isinstance(records, list)
            or str(header.get("page")) != "1" or str(header.get("pages")) != "1"
            or str(header.get("total")) != str(total) or len(records) != total):
        raise ValueError(f"Cobertura ou paginação divergente da API WDI: {name}")
    return header, records


def _read(snapshot):
    names = {"source.json", "observations.xml"}
    names.update(f"{folder}/{code}.json" for folder, code in product(("data", "metadata"), INDICATORS))
    if snapshot.parameters != PARAMETERS or {entry["name"] for entry in snapshot.files} != names:
        raise ValueError("Arquivos ou parâmetros divergentes do recorte WDI.")

    _, (source,) = _page(snapshot.directory, "source.json", 1)
    if source["id"] != SOURCE_ID or source["name"] != DATASET:
        raise ValueError("Metadados da fonte WDI divergentes.")
    updated = date.fromisoformat(source["lastupdated"]).isoformat()
    expected = set(product(COUNTRIES, YEARS))
    rows = []
    for code in INDICATORS:
        _, (indicator,) = _page(snapshot.directory, f"metadata/{code}.json", 1)
        if (indicator["id"] != code or indicator["source"]["id"] != SOURCE_ID
                or not indicator["sourceNote"] or not indicator["sourceOrganization"]):
            raise ValueError(f"Metadados de indicador WDI divergentes: {code}")

        header, records = _page(snapshot.directory, f"data/{code}.json", len(expected))
        if header.get("sourceid") != SOURCE_ID or header.get("lastupdated") != updated:
            raise ValueError(f"Fonte ou data de atualização divergente: {code}")
        remaining = expected.copy()
        for record in records:
            country, year = record["countryiso3code"], int(record["date"])
            value = record["value"]
            if record["indicator"]["id"] != code or (country, year) not in remaining:
                raise ValueError(f"Observação WDI inesperada ou duplicada: {country}, {code}, {year}")
            if type(value) not in (int, Decimal):
                raise ValueError(f"Valor WDI ausente ou não numérico: {country}, {code}, {year}")
            remaining.remove((country, year))
            rows.append((country, code, year, value))

    return rows, dict(observation_rows=len(rows), country_count=len(COUNTRIES),
                      indicator_count=len(INDICATORS), year_count=len(YEARS), last_updated=updated)


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    rows, statistics = _read(snapshot)
    return postgres.publish(SOURCE, "observations", STRUCTURE, COLUMNS, rows, snapshot, statistics)


def validate():
    publication = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, publication["snapshot_id"], verify=True)
    rows, statistics = _read(snapshot)
    if publication != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("O manifesto publicado diverge do snapshot local.")
    postgres.verify_rows(SOURCE, "observations", COLUMNS, rows)
    return dict(snapshot_id=snapshot.id, **statistics)
