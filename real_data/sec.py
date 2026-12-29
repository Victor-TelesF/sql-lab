"""Every XBRL fact that Apple and General Electric reported to the SEC, from locally obtained JSON files."""

from decimal import Decimal
import json
from pathlib import Path
from shutil import copyfile

from . import postgres, snapshots


SOURCE = "sec"
CIKS = ("0000040545", "0000320193")
PARAMETERS = dict(ciks=list(CIKS), taxonomies="all", concepts="all", units="all", forms="all")
FILES = {f"{product}/CIK{cik}.json": f"https://data.sec.gov/{endpoint}/CIK{cik}.json"
         for cik in CIKS for product, endpoint in (("submissions", "submissions"),
                                                   ("companyfacts", "api/xbrl/companyfacts"))}
COMPANY_COLUMNS = ("cik", "entity_name")
CONCEPT_COLUMNS = ("taxonomy", "concept", "label", "description")
FILING_COLUMNS = ("cik", "accession", "form", "filed", "fiscal_year", "fiscal_period", "report_date",
                  "primary_document")
FACT_COLUMNS = ("cik", "accession", "taxonomy", "concept", "unit", "period_start", "period_end", "value", "frame")
STRUCTURE = """
-- The first edition had three annual indicators, with the unit in concepts. Replace it in the same transaction.
DO $$ BEGIN
    IF to_regclass('sec.concepts') IS NOT NULL AND NOT EXISTS (
        SELECT FROM information_schema.columns
        WHERE table_schema = 'sec' AND table_name = 'concepts' AND column_name = 'taxonomy'
    ) THEN
        DROP TABLE sec.facts, sec.filings, sec.concepts, sec.companies;
        DROP FUNCTION IF EXISTS sec.check_fact_period();
    END IF;
END $$;
CREATE TABLE IF NOT EXISTS sec.companies (
    cik text PRIMARY KEY CHECK (cik ~ '^[0-9]{10}$'),
    entity_name text NOT NULL CHECK (entity_name <> '')
);
CREATE TABLE IF NOT EXISTS sec.concepts (
    taxonomy text NOT NULL CHECK (taxonomy <> ''),
    concept text NOT NULL CHECK (concept <> ''),
    label text CHECK (label <> ''),
    description text CHECK (description <> ''),
    PRIMARY KEY (taxonomy, concept)
);
CREATE TABLE IF NOT EXISTS sec.filings (
    cik text NOT NULL REFERENCES sec.companies,
    accession text NOT NULL CHECK (accession <> ''),
    form text NOT NULL CHECK (form <> ''),
    filed date NOT NULL,
    fiscal_year smallint,
    fiscal_period text CHECK (fiscal_period IN ('Q1', 'Q2', 'Q3', 'Q4', 'FY')),
    report_date date CHECK (report_date <= filed),
    primary_document text CHECK (primary_document <> ''),
    PRIMARY KEY (cik, accession)
);
CREATE TABLE IF NOT EXISTS sec.facts (
    cik text NOT NULL,
    accession text NOT NULL,
    taxonomy text NOT NULL,
    concept text NOT NULL,
    unit text NOT NULL CHECK (unit <> ''),
    period_start date,
    period_end date NOT NULL,
    value numeric NOT NULL,
    frame text CHECK (frame <> ''),
    UNIQUE NULLS NOT DISTINCT (cik, taxonomy, concept, unit, period_end, period_start, accession),
    FOREIGN KEY (cik, accession) REFERENCES sec.filings,
    FOREIGN KEY (taxonomy, concept) REFERENCES sec.concepts,
    CHECK (period_start <= period_end)
);
CREATE INDEX IF NOT EXISTS facts_accession_idx ON sec.facts (cik, accession);
CREATE INDEX IF NOT EXISTS facts_concept_idx ON sec.facts (concept);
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


def _submissions(document):
    """Return the metadata of each filing in the recent history of a company."""
    recent = document["filings"]["recent"]
    fields = ("accessionNumber", "form", "filingDate", "reportDate", "primaryDocument")
    return {accession: details for accession, *details in zip(*(recent[field] for field in fields), strict=True)}


def _read(snapshot):
    if snapshot.parameters != PARAMETERS or {f["name"]: f["url"] for f in snapshot.files} != FILES:
        raise ValueError("Parâmetros ou arquivos divergentes da SEC.")
    companies, concepts, documents, observations = [], {}, {}, []
    for cik in CIKS:
        name = f"CIK{cik}.json"
        submissions = json.loads((snapshot.directory / "submissions" / name).read_bytes())
        facts = json.loads((snapshot.directory / "companyfacts" / name).read_bytes(), parse_float=Decimal)
        if submissions["cik"] != cik or facts["cik"] != int(cik):
            raise ValueError(f"Identidade da empresa divergente: {name}.")
        companies.append((cik, submissions["name"]))
        recent = _submissions(submissions)
        for taxonomy, taxonomy_concepts in facts["facts"].items():
            for concept, details in taxonomy_concepts.items():
                definition = (details["label"] or None, details["description"] or None)
                if concepts.setdefault((taxonomy, concept), definition) != definition:
                    raise ValueError(f"Definição divergente entre empresas: {taxonomy}:{concept}.")
                for unit, disclosures in details["units"].items():
                    for fact in disclosures:
                        accession, form, filed = fact["accn"], fact["form"], fact["filed"]
                        # Older filings are outside the recent history: only the facts file describes them.
                        listed = recent.get(accession, (form, filed, "", ""))
                        filing = (form, filed, fact["fy"], fact["fp"], listed[2] or None, listed[3] or None)
                        if [form, filed] != list(listed[:2]) or documents.setdefault(
                            (cik, accession), filing,
                        ) != filing:
                            raise ValueError(f"Fato sem filing compatível: {cik} {accession}.")
                        observations.append((cik, accession, taxonomy, concept, unit, fact.get("start"), fact["end"],
                                             fact["val"], fact.get("frame")))
    tables = {
        "companies": (COMPANY_COLUMNS, companies),
        "concepts": (CONCEPT_COLUMNS, [(*key, *definition) for key, definition in concepts.items()]),
        "filings": (FILING_COLUMNS, [(*key, *filing) for key, filing in documents.items()]),
        "facts": (FACT_COLUMNS, observations),
    }
    return tables, dict(facts=len(observations), filings=len(documents), concepts=len(concepts))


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
