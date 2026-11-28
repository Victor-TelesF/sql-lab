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
COMPANY_COLUMNS = ("cik", "entity_name")
CONCEPT_COLUMNS = ("concept", "unit")
FILING_COLUMNS = ("cik", "accession", "form", "filed", "report_date", "primary_document")
FACT_COLUMNS = ("cik", "accession", "concept", "period_start", "period_end", "value")
STRUCTURE = """
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_class WHERE oid=to_regclass('sec.filings') AND relkind='v') THEN
        DROP VIEW sec.filings;
    END IF;
END $$;
CREATE TABLE IF NOT EXISTS sec.companies (
    cik text PRIMARY KEY CHECK (cik ~ '^[0-9]{10}$'),
    entity_name text NOT NULL CHECK (entity_name <> '')
);
CREATE TABLE IF NOT EXISTS sec.concepts (
    concept text PRIMARY KEY CHECK (concept <> ''),
    unit text NOT NULL CHECK (unit <> '')
);
CREATE TABLE IF NOT EXISTS sec.filings (
    cik text NOT NULL REFERENCES sec.companies,
    accession text NOT NULL CHECK (accession <> ''),
    form text NOT NULL CHECK (form IN ('10-K', '10-K/A')),
    filed date NOT NULL,
    report_date date NOT NULL CHECK (report_date <= filed),
    primary_document text NOT NULL CHECK (primary_document <> ''),
    PRIMARY KEY (cik, accession)
);
CREATE TABLE IF NOT EXISTS sec.facts (
    cik text NOT NULL,
    accession text NOT NULL,
    concept text NOT NULL REFERENCES sec.concepts,
    period_start date,
    period_end date NOT NULL,
    value numeric NOT NULL,
    PRIMARY KEY (cik, accession, concept, period_end),
    FOREIGN KEY (cik, accession) REFERENCES sec.filings,
    CHECK (period_start <= period_end)
);
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_attribute WHERE attrelid='sec.facts'::regclass
               AND attname='entity_name' AND NOT attisdropped) THEN
        INSERT INTO sec.companies SELECT DISTINCT cik, entity_name FROM sec.facts;
        INSERT INTO sec.concepts SELECT DISTINCT concept, unit FROM sec.facts;
        INSERT INTO sec.filings
        SELECT DISTINCT cik, accession, form, filed, report_date, primary_document FROM sec.facts;
        ALTER TABLE sec.facts
            ADD FOREIGN KEY (cik, accession) REFERENCES sec.filings,
            ADD FOREIGN KEY (concept) REFERENCES sec.concepts,
            DROP COLUMN entity_name,
            DROP COLUMN unit,
            DROP COLUMN form,
            DROP COLUMN filed,
            DROP COLUMN report_date,
            DROP COLUMN primary_document;
    END IF;
END $$;

CREATE OR REPLACE FUNCTION sec.check_fact_period() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    filing_end date;
BEGIN
    IF TG_TABLE_NAME = 'facts' THEN
        SELECT report_date INTO filing_end FROM sec.filings
        WHERE (cik, accession)=(NEW.cik, NEW.accession) FOR SHARE;
        IF NEW.period_end > filing_end THEN
            RAISE EXCEPTION 'Exercício do fato posterior ao encerramento do relatório' USING ERRCODE='check_violation';
        END IF;
    ELSIF EXISTS (
        SELECT FROM sec.facts WHERE (cik, accession)=(OLD.cik, OLD.accession) AND period_end>NEW.report_date
    ) THEN
        RAISE EXCEPTION 'Exercício do fato posterior ao encerramento do relatório' USING ERRCODE='check_violation';
    END IF;
    RETURN NEW;
END;
$$;
CREATE OR REPLACE TRIGGER check_fact_period BEFORE INSERT OR UPDATE OF cik, accession, period_end
ON sec.facts FOR EACH ROW EXECUTE FUNCTION sec.check_fact_period();
CREATE OR REPLACE TRIGGER check_fact_period BEFORE UPDATE OF report_date
ON sec.filings FOR EACH ROW EXECUTE FUNCTION sec.check_fact_period();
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


def _read(snapshot):
    if snapshot.parameters != PARAMETERS or {f["name"]: f["url"] for f in snapshot.files} != FILES:
        raise ValueError("Parâmetros ou arquivos divergentes do recorte SEC.")
    companies, documents, observations = [], {}, []
    for cik in CIKS:
        name = f"CIK{cik}.json"
        submissions = json.loads((snapshot.directory / "submissions" / name).read_bytes())
        facts = json.loads((snapshot.directory / "companyfacts" / name).read_bytes(), parse_float=Decimal)
        if submissions["cik"] != cik or facts["cik"] != int(cik):
            raise ValueError(f"Identidade da empresa divergente: {name}.")
        companies.append((cik, submissions["name"]))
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
                documents[cik, accession] = (cik, accession, *filing)
                observations.append((cik, accession, concept, start, end, fact["val"]))
            if originals != periods.keys():
                raise ValueError(f"Cobertura original incompleta: {cik} {concept}.")
    tables = {
        "companies": (COMPANY_COLUMNS, companies),
        "concepts": (CONCEPT_COLUMNS, list(UNITS.items())),
        "filings": (FILING_COLUMNS, list(documents.values())),
        "facts": (FACT_COLUMNS, observations),
    }
    statistics = dict(facts=len(observations), filings=len(documents),
                      series=len({(cik, concept, start, end) for cik, _, concept, start, end, _ in observations}))
    return tables, statistics


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    tables, statistics = _read(snapshot)
    return postgres.publish_tables(SOURCE, STRUCTURE, tables, snapshot, statistics)


def validate():
    manifest = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True)
    tables, statistics = _read(snapshot)
    if manifest != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("Manifesto PostgreSQL divergente do snapshot SEC.")
    postgres.verify_tables(SOURCE, tables)
    return dict(snapshot_id=snapshot.id, **statistics)
