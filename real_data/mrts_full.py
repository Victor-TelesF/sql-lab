"""Every monthly U.S. retail series in the Census Bureau's 2026 annual revision, in schema mrts_full."""

from datetime import date, datetime
from pathlib import Path
import re
from shutil import copyfile

from . import postgres, snapshots


SOURCE = "mrts_full"
WORKBOOK = "benchsales26.xlsx"
ORIGIN = (
    "https://www.census.gov/retail/mrts/www/benchmark/2026/excel/benchsales26.xlsx",
    441_168, "e1243966e8e40ea1b99ddb7158f2224ba91147bc40b7a47c2ab7b398077d8796",
)
ADJUSTMENTS = {"NOT ADJUSTED": False, "ADJUSTED(2)": True}
FIRST_YEAR, LAST_YEAR = 1992, 2026
LAST_MONTH = date(2026, 8, 1)
STAGES = {"": "revised", "(p)": "preliminary", "(a)": "advance"}
MISSING = {"(S)": "S", "(NA)": "NA", "(*)": "*"}
# Rows without a single NAICS code, under the codes that the Census Bureau gives them in its bulk file.
UNCODED = {
    "Retail and food services sales, total": "44X72",
    "Retail sales and food services excl motor vehicle and parts": "44Y72",
    "Retail sales and food services excl gasoline stations": "44Z72",
    "Retail sales and food services excl motor vehicle and parts and gasoline stations": "44W72",
    "Retail sales, total": "44000",
    "Retail sales, total (excl. motor vehicle and parts dealers)": "4400A",
    "GAFO(1)": "4400C",
}
COMBINED = {"4411,4412": "441X", "442,443": "4423X", "722513, 722514, 722515": "72251X"}
CATEGORY_COUNT, ADJUSTED_COUNT = 64, 38
PARAMETERS = dict(
    geography="US",
    first_month=f"{FIRST_YEAR}-01",
    last_month=f"{LAST_MONTH:%Y-%m}",
    categories="all in the workbook",
    seasonally_adjusted=[False, True],
    measure="monthly sales",
    unit="millions of current U.S. dollars",
    annual_revision="2026-09-28",
    attribution="U.S. Census Bureau, Monthly Retail Trade and Food Services Survey",
    reuse_policy="https://www.census.gov/about/policies/open-gov.html",
    citation_guidance="https://www.census.gov/about/policies/citation.html",
    adaptation="Reshaped the annual sales workbook to monthly rows; kept unpublished cells with their mark.",
)
CATEGORY_COLUMNS = ("category_code", "naics_codes", "name")
COLUMNS = ("month", "category_code", "seasonally_adjusted", "sales_million_usd", "missing_mark", "release_stage")
STRUCTURE = """
CREATE TABLE IF NOT EXISTS mrts_full.categories (
    category_code text PRIMARY KEY CHECK (category_code <> ''),
    naics_codes text CHECK (naics_codes <> ''),
    name text NOT NULL CHECK (name <> '')
);
CREATE TABLE IF NOT EXISTS mrts_full.sales (
    month date NOT NULL CHECK (extract(day FROM month) = 1),
    category_code text NOT NULL REFERENCES mrts_full.categories,
    seasonally_adjusted boolean NOT NULL,
    sales_million_usd integer CHECK (sales_million_usd > 0),
    missing_mark text CHECK (missing_mark IN ('S', 'NA', '*')),
    release_stage text NOT NULL CHECK (release_stage IN ('revised', 'preliminary', 'advance')),
    PRIMARY KEY (category_code, seasonally_adjusted, month),
    CHECK ((sales_million_usd IS NULL) = (missing_mark IS NOT NULL))
);
"""


def configure(parser):
    parser.description = "Adquire a planilha da revisão anual de 2026 do MRTS, com todas as categorias desde 1992."
    parser.add_argument("--from-directory", type=Path, help="Pasta com o XLSX oficial preservado.")


def _check_edition(entry):
    if entry["name"] != WORKBOOK or (entry["url"], entry["bytes"], entry["sha256"]) != ORIGIN:
        raise ValueError(f"Arquivo fora da edição fixada do MRTS: {entry['name']}.")


def acquire(args):
    def collect(directory):
        url = ORIGIN[0]
        if args.from_directory is None:
            entry = snapshots.download(directory, WORKBOOK, url)
        else:
            target = directory / WORKBOOK
            copyfile(args.from_directory / WORKBOOK, target)
            entry = dict(name=WORKBOOK, url=url, bytes=target.stat().st_size, sha256=snapshots.sha256(target),
                         acquisition="local import")
        _check_edition(entry)
        yield entry

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _months(header, year):
    """Return (month, release stage) for each published month of a sheet."""
    months = []
    for cell in header:
        if not cell:
            break
        label, stage = re.fullmatch(r"(\w{3}\.? \d{4})(\([pa]\))?", cell).groups(default="")
        months.append((datetime.strptime(label.replace(".", ""), "%b %Y").date(), STAGES[stage]))
    last = LAST_MONTH.month if year == LAST_YEAR else 12
    if [month for month, _ in months] != [date(year, number, 1) for number in range(1, last + 1)]:
        raise ValueError(f"Meses divergentes na aba MRTS de {year}.")
    return months


def _category(code, label):
    """Return the category code, the published NAICS codes and the name, without its footnote mark."""
    if isinstance(code, float) and code.is_integer():
        code = str(int(code))
    if not code:
        return UNCODED[label], None, label.removesuffix("(1)")
    return COMBINED.get(code, code), code, label


def _read(snapshot):
    from python_calamine import CalamineWorkbook

    if snapshot.parameters != PARAMETERS or len(snapshot.files) != 1:
        raise ValueError("Arquivos ou parâmetros divergentes do MRTS completo.")
    _check_edition(snapshot.files[0])

    categories, rows, series = {}, {}, None
    with CalamineWorkbook.from_path(snapshot.directory / WORKBOOK) as workbook:
        if set(workbook.sheet_names) != {str(year) for year in range(FIRST_YEAR, LAST_YEAR + 1)}:
            raise ValueError("Abas anuais divergentes na planilha MRTS.")
        for year in range(FIRST_YEAR, LAST_YEAR + 1):
            sheet = workbook.get_sheet_by_name(str(year)).to_python()
            months = _months(sheet[4][2:14], year)
            adjustment, found = None, set()
            for code, label, *cells in sheet[5:]:
                if label in ADJUSTMENTS:
                    adjustment = ADJUSTMENTS[label]
                    continue
                if not label.strip():  # blank lines and footnotes, which use the first column only
                    continue
                category, naics, name = _category(code, label)
                # Labels of adjusted rows differ in punctuation; the unadjusted block comes first and has them all.
                if not adjustment and categories.setdefault(category, (category, naics, name)) != (category, naics, name):
                    raise ValueError(f"Categoria MRTS com rótulo divergente em {year}: {category}.")
                if category not in categories or (category, adjustment) in found:
                    raise ValueError(f"Série MRTS inesperada ou duplicada em {year}: {category}.")
                found.add((category, adjustment))
                if any(cell != "" for cell in cells[len(months):12]):
                    raise ValueError(f"Valor sem mês na aba MRTS de {year}: {category}.")
                for (month, stage), value in zip(months, cells):
                    mark = MISSING.get(value) if isinstance(value, str) else None
                    if mark is None and not (isinstance(value, float) and value.is_integer() and value > 0):
                        raise ValueError(f"Estimativa MRTS inválida: {category}, {month}: {value!r}.")
                    rows[month, category, adjustment] = (None if mark else int(value), mark, stage)
            series = series or found
            if found != series:
                raise ValueError(f"Séries divergentes na aba MRTS de {year}.")
    adjusted = sum(adjustment for _, adjustment in series)
    if (len(categories), adjusted, len(series)) != (CATEGORY_COUNT, ADJUSTED_COUNT, CATEGORY_COUNT + ADJUSTED_COUNT):
        raise ValueError("Quantidade de séries MRTS divergente da edição avaliada.")

    observations = [(*key, *values) for key, values in rows.items()]
    statistics = dict(observation_rows=len(observations), published=sum(row[3] is not None for row in observations),
                      month_count=len({row[0] for row in observations}), category_count=len(categories),
                      adjusted_category_count=adjusted)
    return {"categories": (CATEGORY_COLUMNS, list(categories.values())),
            "sales": (COLUMNS, observations)}, statistics


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    tables, statistics = _read(snapshot)
    return postgres.publish_tables(SOURCE, STRUCTURE, tables, snapshot, statistics)


def validate():
    manifest = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True)
    tables, statistics = _read(snapshot)
    if manifest != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("O manifesto publicado diverge do snapshot local.")
    postgres.verify_tables(SOURCE, tables)
    return dict(snapshot_id=snapshot.id, **statistics)
