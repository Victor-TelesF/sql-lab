"""Monthly U.S. retail sales from the Census Bureau's 2026 annual revision."""

from datetime import date, datetime
from itertools import product
from pathlib import Path
from shutil import copyfile

from . import postgres, snapshots


SOURCE = "mrts"
YEARS = range(2018, 2025)
CATEGORIES = ("44000", "441", "444", "445", "447", "448", "452", "454")
ADJUSTMENTS = {"NOT ADJUSTED": False, "ADJUSTED(2)": True}
WORKBOOK = "benchsales26.xlsx"
BULK = "MRTS-mf.zip"
ORIGIN = {
    WORKBOOK: (
        "https://www.census.gov/retail/mrts/www/benchmark/2026/excel/benchsales26.xlsx",
        441_168, "e1243966e8e40ea1b99ddb7158f2224ba91147bc40b7a47c2ab7b398077d8796",
    ),
    BULK: (
        "https://www.census.gov/econ_getzippedfile/?programCode=MRTS",
        739_647, "294c470390ede0e14856521aa642a1ca5dfcde2a874742454fd70df74482ab0f",
    ),
}
PARAMETERS = dict(
    geography="US",
    first_month="2018-01",
    last_month="2024-12",
    categories=list(CATEGORIES),
    seasonally_adjusted=list(ADJUSTMENTS.values()),
    measure="monthly sales",
    unit="millions of current U.S. dollars",
    annual_revision="2026-09-28",
    comparison_release="2026-11-17",
    attribution="U.S. Census Bureau, Monthly Retail Trade and Food Services Survey",
    reuse_policy="https://www.census.gov/about/policies/open-gov.html",
    citation_guidance="https://www.census.gov/about/policies/citation.html",
    adaptation="Selected U.S. categories and months; reshaped the annual sales workbook to monthly rows.",
)
COLUMNS = ("month", "category_code", "seasonally_adjusted", "sales_million_usd")
STRUCTURE = """
CREATE TABLE IF NOT EXISTS mrts.sales (
    month date NOT NULL CHECK (month >= '2018-01-01' AND month < '2025-01-01'
                               AND extract(day FROM month) = 1),
    category_code text NOT NULL CHECK (category_code IN ('44000', '441', '444', '445', '447', '448', '452', '454')),
    seasonally_adjusted boolean NOT NULL,
    sales_million_usd integer NOT NULL CHECK (sales_million_usd > 0),
    PRIMARY KEY (category_code, seasonally_adjusted, month)
);
"""


def configure(parser):
    parser.description = "Adquire as edições fixas do MRTS para o painel de 2018 a 2024."
    parser.add_argument("--from-directory", type=Path, help="Pasta com o XLSX e o ZIP oficiais preservados.")


def _check_edition(entry):
    name = entry["name"]
    if (entry["url"], entry["bytes"], entry["sha256"]) != ORIGIN[name]:
        raise ValueError(f"Arquivo fora da edição fixada do MRTS: {name}. Use os arquivos da avaliação.")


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


def _read(snapshot):
    from python_calamine import CalamineWorkbook

    if snapshot.parameters != PARAMETERS or {entry["name"] for entry in snapshot.files} != ORIGIN.keys():
        raise ValueError("Arquivos ou parâmetros divergentes do recorte MRTS.")
    for entry in snapshot.files:
        _check_edition(entry)

    rows = []
    with CalamineWorkbook.from_path(snapshot.directory / WORKBOOK) as workbook:
        for year in YEARS:
            sheet = workbook.get_sheet_by_name(str(year)).to_python()
            months = [datetime.strptime(cell.replace(".", ""), "%b %Y").date() for cell in sheet[4][2:14]]
            if months != [date(year, month, 1) for month in range(1, 13)]:
                raise ValueError(f"Meses divergentes na aba MRTS de {year}.")
            remaining = set(product(months, CATEGORIES, ADJUSTMENTS.values()))
            adjustment = None
            for code, label, *cells in sheet[5:]:
                if label in ADJUSTMENTS:
                    adjustment = ADJUSTMENTS[label]
                    continue
                if not code and label == "Retail sales, total":
                    code = "44000"
                elif isinstance(code, float) and code.is_integer():
                    code = str(int(code))
                if code not in CATEGORIES:
                    continue
                for month, value in zip(months, cells[:12], strict=True):
                    key = month, code, adjustment
                    if key not in remaining:
                        raise ValueError(f"Observação MRTS inesperada ou duplicada: {key}.")
                    if not isinstance(value, float) or not value.is_integer() or value <= 0:
                        raise ValueError(f"Estimativa MRTS ausente ou inválida: {key}.")
                    remaining.remove(key)
                    rows.append((*key, int(value)))
            if remaining:
                raise ValueError(f"Cobertura incompleta na aba MRTS de {year}: faltam {len(remaining)} observações.")

    return rows, dict(observation_rows=len(rows), month_count=len(YEARS) * 12,
                      category_count=len(CATEGORIES), adjustment_count=len(ADJUSTMENTS))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    rows, statistics = _read(snapshot)
    return postgres.publish(SOURCE, "sales", STRUCTURE, COLUMNS, rows, snapshot, statistics)


def validate():
    publication = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, publication["snapshot_id"], verify=True)
    rows, statistics = _read(snapshot)
    if publication != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("O manifesto publicado diverge do snapshot local.")
    postgres.verify_rows(SOURCE, "sales", COLUMNS, rows)
    return dict(snapshot_id=snapshot.id, **statistics)
