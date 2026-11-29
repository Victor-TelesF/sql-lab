"""Monthly U.S. manufacturing estimates from the Census Bureau's November 2026 release."""

import csv
from datetime import date, datetime
from io import TextIOWrapper
from itertools import groupby, product
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

from . import postgres, snapshots


SOURCE = "m3"
BULK = "M3-mf.zip"
EDITION = "Tuesday, 03-Nov-26 09:05:43 EST"
MONTHS = tuple(date(year, month, 1) for year, month in product(range(2018, 2026), range(1, 13)))
CATEGORIES = ("MTM", "MDM", "MNM", "31S", "32S", "33S", "34S", "36S")
MEASURES = ("NO", "VS", "TI")
ADJUSTMENTS = {"0": False, "1": True}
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
    first_month="2018-01",
    last_month="2025-12",
    categories=list(CATEGORIES),
    measures=list(MEASURES),
    seasonally_adjusted=list(ADJUSTMENTS.values()),
    unit="millions of current U.S. dollars",
    release="2026-11-03",
    source_updated_on=EDITION,
    attribution="U.S. Census Bureau, Manufacturers’ Shipments, Inventories, and Orders (M3) Survey",
    reuse_policy="https://www.census.gov/about/policies/open-gov.html",
    citation_guidance="https://www.census.gov/about/policies/citation.html",
    adaptation="Selected U.S. categories, measures and months; preserved the published integer values.",
)
COLUMNS = ("month", "category_code", "measure_code", "seasonally_adjusted", "value_million_usd")
STRUCTURE = """
CREATE TABLE IF NOT EXISTS m3.observations (
    month date NOT NULL CHECK (month >= '2018-01-01' AND month < '2026-01-01'
                               AND extract(day FROM month) = 1),
    category_code text NOT NULL CHECK (category_code IN ('MTM', 'MDM', 'MNM', '31S', '32S', '33S', '34S', '36S')),
    measure_code text NOT NULL CHECK (measure_code IN ('NO', 'VS', 'TI')),
    seasonally_adjusted boolean NOT NULL,
    value_million_usd integer NOT NULL CHECK (value_million_usd > 0),
    PRIMARY KEY (category_code, measure_code, seasonally_adjusted, month)
);
"""


def configure(parser):
    parser.description = "Adquire a edição fixa do M3 para o painel de 2018 a 2025."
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
    category_codes = {index: code for index, code, *_ in sections["CATEGORIES"][1:] if code in CATEGORIES}
    measure_codes = {index: code for index, code, _, unit in sections["DATA TYPES"][1:]
                     if code in MEASURES and unit == "MLN$"}
    country, = (index for index, code, _ in sections["GEO LEVELS"][1:] if code == "US")
    if next(lines, None) != ["per_idx", "cat_idx", "dt_idx", "geo_idx", "is_adj", "val"]:
        raise ValueError("Cabeçalho de dados divergente no CSV do M3.")

    rows = []
    selected_months = set(MONTHS)
    remaining = set(product(MONTHS, CATEGORIES, MEASURES, ADJUSTMENTS.values()))
    for period, category, measure, geography, adjusted, value in lines:
        if geography != country or category not in category_codes or measure not in measure_codes:
            continue
        month = months[period]
        if month not in selected_months:
            continue
        key = month, category_codes[category], measure_codes[measure], ADJUSTMENTS[adjusted]
        if key not in remaining:
            raise ValueError(f"Observação M3 inesperada ou duplicada: {key}.")
        if not (value.isascii() and value.isdecimal() and int(value) > 0):
            raise ValueError(f"Estimativa M3 ausente ou inválida: {key}.")
        remaining.remove(key)
        rows.append((*key, int(value)))
    if remaining:
        raise ValueError(f"Cobertura incompleta do M3: faltam {len(remaining)} observações.")
    return rows


def _read(snapshot):
    if snapshot.parameters != PARAMETERS or {entry["name"] for entry in snapshot.files} != ORIGIN.keys():
        raise ValueError("Arquivos ou parâmetros divergentes do recorte M3.")
    for entry in snapshot.files:
        _check_edition(entry)

    with ZipFile(snapshot.directory / BULK) as archive, archive.open("M3-mf.csv") as member:
        with TextIOWrapper(member, encoding="utf-8-sig", newline="") as stream:
            rows = _read_csv(stream)
    return rows, dict(observation_rows=len(rows), month_count=len(MONTHS), category_count=len(CATEGORIES),
                      measure_count=len(MEASURES), adjustment_count=len(ADJUSTMENTS))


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
