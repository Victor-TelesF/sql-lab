"""Monthly all-items CPI-U for the U.S. city average, 2015–2024."""

from datetime import date
from decimal import Decimal
import json
from pathlib import Path
from shutil import copyfile

from . import postgres, snapshots


SOURCE = "bls_cpi"
SERIES = "CUUR0000SA0"
FILES = {
    "index.json": (
        f"https://api.bls.gov/publicAPI/v2/timeseries/data/{SERIES}?startyear=2015&endyear=2024",
        "c35dc451f855c918dcf1594b04231ae464a4593cc4c80e55ee260b5ca0dcd4dc",
    ),
    "bls-202412-monthly.csv": (
        "https://www.bls.gov/cpi/tables/supplemental-files/historical-cpi-u-202412.pdf",
        "cd7fbff66c4cb81629adbdeb0ce9276e426cd4b842fac412a61bf3eebaf50780",
    ),
}
PARAMETERS = dict(
    series_id=SERIES, first_month="2015-01", last_month="2024-12", base="1982–84=100",
    seasonally_adjusted=False, geography="U.S. city average", items="All items",
    population="All urban consumers", attribution="U.S. Bureau of Labor Statistics",
    terms="https://www.bls.gov/bls/linksite.htm",
    reference="Local CSV extract of 2015–2024 monthly rows from the December 2024 historical CPI-U supplement.",
)
COLUMNS = ("month", "index_value")
STRUCTURE = """
CREATE TABLE IF NOT EXISTS bls_cpi.observations (
    month date PRIMARY KEY CHECK (month BETWEEN '2015-01-01' AND '2024-12-01'
                                  AND extract(day FROM month) = 1),
    index_value numeric(7,3) NOT NULL CHECK (index_value > 0 AND index_value <> 'NaN'::numeric)
);
"""


def configure(parser):
    parser.add_argument("--from-directory", type=Path, required=True,
                        help="Pasta com o JSON da API e a extração CSV do suplemento do BLS.")


def _check_file(entry):
    if (entry["url"], entry["sha256"]) != FILES[entry["name"]]:
        raise ValueError(f"Arquivo fora da edição avaliada do CPI-U: {entry['name']}.")


def acquire(args):
    def collect(directory):
        for name, (url, _) in FILES.items():
            target = directory / name
            copyfile(args.from_directory / name, target)
            entry = dict(name=name, url=url, bytes=target.stat().st_size, sha256=snapshots.sha256(target))
            _check_file(entry)
            yield entry

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _read(snapshot):
    if snapshot.parameters != PARAMETERS or {f["name"] for f in snapshot.files} != FILES.keys():
        raise ValueError("Inventário ou parâmetros divergentes do CPI-U.")
    for entry in snapshot.files:
        _check_file(entry)
    response = json.loads((snapshot.directory / "index.json").read_text(encoding="utf-8"))
    series, = response["Results"]["series"]
    if response["status"] != "REQUEST_SUCCEEDED" or series["seriesID"] != SERIES:
        raise ValueError("Resposta da API incompatível com o recorte CPI-U.")

    expected = {(str(y), f"M{m:02d}"): date(y, m, 1) for y in range(2015, 2025) for m in range(1, 13)}
    rows = []
    for record in series["data"]:
        month = expected.pop((record["year"], record["period"]), None)
        if month is None:
            raise ValueError("Mês repetido ou fora do recorte CPI-U.")
        rows.append((month, Decimal(record["value"])))
    if expected:
        raise ValueError("Cobertura mensal incompleta do CPI-U.")
    return rows, dict(observation_rows=len(rows))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    rows, statistics = _read(snapshot)
    return postgres.publish(SOURCE, "observations", STRUCTURE, COLUMNS, rows, snapshot, statistics)


def validate():
    publication = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, publication["snapshot_id"], verify=True)
    rows, statistics = _read(snapshot)
    if publication != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("O manifesto CPI-U publicado diverge do snapshot local.")
    postgres.verify_rows(SOURCE, "observations", COLUMNS, rows)
    return dict(snapshot_id=snapshot.id, **statistics)
