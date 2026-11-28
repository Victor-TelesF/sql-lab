"""Import locally obtained SEC Company Facts and Submissions JSON for annual comparisons."""

from datetime import date, timedelta
from decimal import Decimal
import json
from pathlib import Path
from shutil import copyfile

from . import postgres, snapshots


SOURCE = "sec"
CIKS = ("0000040545", "0000320193")
YEARS = (2022, 2023, 2024)
CUTOFF = "2025-12-31"
UNITS = {"Assets": "USD", "NetIncomeLoss": "USD", "EarningsPerShareDiluted": "USD/shares"}
FORMS = ("10-K", "10-K/A")
PARAMETERS = dict(ciks=list(CIKS), fiscal_years=list(YEARS), filed_through=CUTOFF,
                  taxonomy="us-gaap", units=UNITS, forms=list(FORMS))
FILES = {f"{product}/CIK{cik}.json": f"https://data.sec.gov/{endpoint}/CIK{cik}.json"
         for cik in CIKS for product, endpoint in (("submissions", "submissions"),
                                                   ("companyfacts", "api/xbrl/companyfacts"))}
COLUMNS = ("cik", "entity_name", "concept", "unit", "period_start", "period_end", "value",
           "accession", "form", "filed", "report_date", "primary_document")
STRUCTURE = """
CREATE TABLE IF NOT EXISTS sec.facts (
    cik text NOT NULL, entity_name text NOT NULL, concept text NOT NULL, unit text NOT NULL,
    period_start date, period_end date NOT NULL, value numeric NOT NULL,
    accession text NOT NULL, form text NOT NULL, filed date NOT NULL,
    report_date date NOT NULL, primary_document text NOT NULL,
    PRIMARY KEY (cik, accession, concept, period_end),
    CHECK (period_start <= period_end),
    CHECK (period_end <= report_date AND report_date <= filed)
);
CREATE OR REPLACE VIEW sec.filings AS
SELECT DISTINCT cik, entity_name, accession, form, filed, report_date, primary_document FROM sec.facts;
"""


def configure(parser):
    parser.add_argument("--inbox", type=Path, default=snapshots.dataset_root(SOURCE) / "inbox",
                        help="Diretório local com os JSON oficiais em companyfacts/ e submissions/.")


def acquire(args):
    def collect(directory):
        for name, url in FILES.items():
            path = directory / name
            path.parent.mkdir(exist_ok=True)
            copyfile(args.inbox / name, path)
            yield dict(name=name, url=url, bytes=path.stat().st_size, sha256=snapshots.sha256(path))

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _annual_filings(submissions):
    recent = submissions["filings"]["recent"]
    fields = ("accessionNumber", "form", "filingDate", "reportDate", "primaryDocument")
    filings = {}
    ends = {}
    for accession, form, filed, end, document in zip(*(recent[k] for k in fields), strict=True):
        if form not in FORMS or filed > CUTOFF:
            continue
        if accession in filings or not document:
            raise ValueError(f"Documento anual inválido: {accession}.")
        filings[accession] = (form, filed, end, document)
        year = date.fromisoformat(end).year
        if form == "10-K" and year in (*YEARS, YEARS[0] - 1):
            if year in ends:
                raise ValueError(f"Encerramento fiscal ambíguo em {year}.")
            ends[year] = end
    if set(ends) != {*YEARS, YEARS[0] - 1}:
        raise ValueError("Histórico de relatórios anuais insuficiente para delimitar os exercícios.")
    periods = {ends[y]: (date.fromisoformat(ends[y - 1]) + timedelta(days=1)).isoformat() for y in YEARS}
    return filings, periods


def _rows(snapshot):
    if snapshot.parameters != PARAMETERS or {f["name"]: f["url"] for f in snapshot.files} != FILES:
        raise ValueError("Parâmetros ou arquivos divergentes do recorte SEC.")
    rows = []
    for cik in CIKS:
        name = f"CIK{cik}.json"
        submissions = json.loads((snapshot.directory / "submissions" / name).read_bytes())
        facts = json.loads((snapshot.directory / "companyfacts" / name).read_bytes(), parse_float=Decimal)
        if submissions["cik"] != cik or facts["cik"] != int(cik):
            raise ValueError(f"Identidade da empresa divergente: {name}.")
        filings, periods = _annual_filings(submissions)
        for concept, unit in UNITS.items():
            originals = set()
            for fact in facts["facts"]["us-gaap"][concept]["units"][unit]:
                end, start = fact["end"], fact.get("start")
                if fact["form"] not in FORMS or fact["filed"] > CUTOFF or end not in periods:
                    continue
                if start != (None if concept == "Assets" else periods[end]):
                    continue
                accession = fact["accn"]
                filing = filings.get(accession)
                if not filing or filing[:2] != (fact["form"], fact["filed"]) or filing[2] < end:
                    raise ValueError(f"Fato sem filing compatível: {cik} {accession}.")
                if filing[2] == end and filing[0] == "10-K":
                    originals.add(end)
                rows.append((cik, submissions["name"], concept, unit, start, end, fact["val"], accession, *filing))
            if originals != periods.keys():
                raise ValueError(f"Cobertura original incompleta: {cik} {concept}.")
    return rows


def _statistics(rows):
    return dict(facts=len(rows), filings=len({(r[0], r[7]) for r in rows}),
                series=len({(r[0], r[2], r[3], r[4], r[5]) for r in rows}))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    rows = _rows(snapshot)
    return postgres.publish(SOURCE, "facts", STRUCTURE, COLUMNS, rows, snapshot, _statistics(rows))


def validate():
    manifest = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True)
    rows = _rows(snapshot)
    statistics = _statistics(rows)
    if manifest != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("Manifesto PostgreSQL divergente do snapshot SEC.")
    postgres.verify_rows(SOURCE, "facts", COLUMNS, rows)
    return dict(snapshot_id=snapshot.id, **statistics)
