"""Every monthly U.S. manufacturing series in the Census Bureau's M3 full report of November 2026."""

import csv
from datetime import datetime
from decimal import Decimal
from io import TextIOWrapper
from itertools import groupby
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

from . import postgres, snapshots


SOURCE = "m3"
BULK = "M3-mf.zip"
EDITION = "Tuesday, 03-Nov-26 09:05:43 EST"
ADJUSTMENTS = {"0": False, "1": True}
# Dollar estimates go to observations; ratios and percent changes, to indicators.
DOLLARS = "MLN$"
UNITS = {DOLLARS: "million USD", "RATIO": "ratio", "PCT": "percent"}
CATEGORY_COUNT, MEASURE_COUNT = 87, 16
OBSERVATION_COUNT, INDICATOR_COUNT = 288_900, 315_728
HISTORICAL = "https://www.census.gov/manufacturing/m3/prel/historical_data/histshts/naics/"
ORIGIN = {
    BULK: (
        "https://www.census.gov/econ_getzippedfile/?programCode=M3",
        2_574_176, "22d0c6427fb272a7a983455c44bbadce104777d412e2b45cc64f87b010e36dc3",
    ),
    "naicsvsp.xlsx": (
        HISTORICAL + "naicsvsp.xlsx",
        550_966, "3def8287679beb0a885076627be6a977d87639e3ab1f553d9167a8401099ad72",
    ),
    "naicsnop.xlsx": (
        HISTORICAL + "naicsnop.xlsx",
        341_763, "add1040943e406f8ae11ed1f6e70ed23a347cd34f17dffcd560140e8755c4f38",
    ),
    "naicsinvp.xlsx": (
        HISTORICAL + "naicsinvp.xlsx",
        974_835, "8ec724a4c0bc3781b6dbc2617d2bfacead8d931b4d37e92bca0d06a7fbabaf06",
    ),
}
PARAMETERS = dict(
    geography="US",
    first_month="1992-01",
    last_month="2026-09",
    categories="all in the full report",
    measures="all in the full report",
    seasonally_adjusted=list(ADJUSTMENTS.values()),
    unit="millions of current U.S. dollars, ratios and percent changes, by measure",
    release="2026-11-03",
    source_updated_on=EDITION,
    attribution="U.S. Census Bureau, Manufacturers’ Shipments, Inventories, and Orders (M3) Survey",
    reuse_policy="https://www.census.gov/about/policies/open-gov.html",
    citation_guidance="https://www.census.gov/about/policies/citation.html",
    adaptation="Replaced internal indexes with the published codes; split dollar estimates from ratios and percent changes.",
)
CATEGORY_COLUMNS = ("category_code", "name")
MEASURE_COLUMNS = ("measure_code", "name", "unit")
COLUMNS = ("month", "category_code", "measure_code", "seasonally_adjusted", "value_million_usd")
INDICATOR_COLUMNS = (*COLUMNS[:-1], "value")
STRUCTURE = """
-- The first edition had eight categories and three measures from 2018 to 2025. Replace it in the same transaction.
DO $$ BEGIN
    IF to_regclass('m3.observations') IS NOT NULL AND to_regclass('m3.categories') IS NULL THEN
        DROP TABLE m3.observations;
    END IF;
END $$;
CREATE TABLE IF NOT EXISTS m3.categories (
    category_code text PRIMARY KEY CHECK (category_code <> ''),
    name text NOT NULL CHECK (name <> '')
);
CREATE TABLE IF NOT EXISTS m3.measures (
    measure_code text PRIMARY KEY CHECK (measure_code <> ''),
    name text NOT NULL CHECK (name <> ''),
    unit text NOT NULL CHECK (unit IN ('million USD', 'ratio', 'percent'))
);
CREATE TABLE IF NOT EXISTS m3.observations (
    month date NOT NULL CHECK (extract(day FROM month) = 1),
    category_code text NOT NULL REFERENCES m3.categories,
    measure_code text NOT NULL REFERENCES m3.measures,
    seasonally_adjusted boolean NOT NULL,
    value_million_usd integer NOT NULL,
    PRIMARY KEY (category_code, measure_code, seasonally_adjusted, month),
    -- Only orders can be negative: cancellations may exceed the new orders of the month.
    CHECK (value_million_usd > 0 OR measure_code = 'NO')
);
CREATE TABLE IF NOT EXISTS m3.indicators (
    month date NOT NULL CHECK (extract(day FROM month) = 1),
    category_code text NOT NULL REFERENCES m3.categories,
    measure_code text NOT NULL REFERENCES m3.measures,
    seasonally_adjusted boolean NOT NULL,
    value numeric NOT NULL,
    PRIMARY KEY (category_code, measure_code, seasonally_adjusted, month)
);
"""


def configure(parser):
    parser.description = "Adquire a edição fixa do M3, com todas as séries desde 1992."
    parser.add_argument("--from-directory", type=Path, help="Pasta com o ZIP e os três XLSX da edição avaliada.")


def _check_edition(entry):
    name = entry["name"]
    if (entry["url"], entry["bytes"], entry["sha256"]) != ORIGIN[name]:
        raise ValueError(f"Arquivo fora da edição fixada do M3: {name}. Use os arquivos da avaliação.")


def acquire(args):
    def collect(directory):
        for name, (url, _, _) in ORIGIN.items():
            if args.from_directory is None:
                entry = snapshots.download(directory, name, url)
            else:
                target = directory / name
                copyfile(args.from_directory / name, target)
                entry = dict(name=name, url=url, bytes=target.stat().st_size, sha256=snapshots.sha256(target),
                             acquisition="local import")
            _check_edition(entry)
            yield entry

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _read_csv(stream):
    sections = {}
    for nonempty, lines in groupby(csv.reader(stream), any):
        if nonempty:
            section, = next(lines)
            if section == "DATA":
                return _observations(sections, lines)
            sections[section] = list(lines)
    raise ValueError("Seção de dados ausente no CSV do M3.")


def _observations(sections, lines):
    if sections["DATA UPDATED ON"] != [EDITION.split(",")]:
        raise ValueError("Data de publicação divergente no CSV do M3.")
    months = {index: datetime.strptime(label, "%b-%Y").date()
              for index, label in sections["TIME PERIODS"][1:]}
    categories = {index: (code, name) for index, code, name, _ in sections["CATEGORIES"][1:]}
    measures = {index: (code, name, UNITS[unit]) for index, code, name, unit in sections["DATA TYPES"][1:]}
    if [row[1] for row in sections["GEO LEVELS"][1:]] != ["US"]:
        raise ValueError("Geografia divergente no CSV do M3.")
    if next(lines, None) != ["per_idx", "cat_idx", "dt_idx", "geo_idx", "is_adj", "val"]:
        raise ValueError("Cabeçalho de dados divergente no CSV do M3.")

    observations, indicators = [], []
    for period, category, measure, _, adjusted, value in lines:
        code, _, unit = measures[measure]
        key = months[period], categories[category][0], code, ADJUSTMENTS[adjusted]
        if unit == UNITS[DOLLARS]:
            observations.append((*key, int(value)))
        else:
            indicators.append((*key, Decimal(value)))
    return {"categories": (CATEGORY_COLUMNS, list(categories.values())),
            "measures": (MEASURE_COLUMNS, list(measures.values())),
            "observations": (COLUMNS, observations),
            "indicators": (INDICATOR_COLUMNS, indicators)}


def _read(snapshot):
    if snapshot.parameters != PARAMETERS or {entry["name"] for entry in snapshot.files} != ORIGIN.keys():
        raise ValueError("Arquivos ou parâmetros divergentes do M3 completo.")
    for entry in snapshot.files:
        _check_edition(entry)

    with ZipFile(snapshot.directory / BULK) as archive, archive.open("M3-mf.csv") as member:
        with TextIOWrapper(member, encoding="utf-8-sig", newline="") as stream:
            tables = _read_csv(stream)
    counts = {table: len(rows) for table, (_, rows) in tables.items()}
    if counts != dict(categories=CATEGORY_COUNT, measures=MEASURE_COUNT,
                      observations=OBSERVATION_COUNT, indicators=INDICATOR_COUNT):
        raise ValueError(f"Cobertura divergente no CSV do M3: {counts}.")
    months = {row[0] for row in tables["observations"][1]}
    return tables, dict(observation_rows=OBSERVATION_COUNT, indicator_rows=INDICATOR_COUNT, month_count=len(months),
                        category_count=CATEGORY_COUNT, measure_count=MEASURE_COUNT)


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
