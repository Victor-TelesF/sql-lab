"""Compare the installed SEC facts with the original JSON files and reproduce the load."""

from argparse import ArgumentParser, Namespace
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
from shutil import copytree
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

from integration import database, lab
from real_data import postgres, sec, snapshots


PUBLICATION = "SELECT snapshot_id, published_at FROM sec.dataset;"
STATISTICS = dict(facts=66_503, filings=153, concepts=1_203)
FIRST_EDITION = """
CREATE SCHEMA sec;
CREATE TABLE sec.dataset (singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton), snapshot_id text NOT NULL,
    manifest jsonb NOT NULL, published_at timestamptz NOT NULL DEFAULT now());
INSERT INTO sec.dataset (snapshot_id, manifest) VALUES (repeat('1', 64), '{}');
CREATE TABLE sec.companies (cik text PRIMARY KEY, entity_name text NOT NULL);
CREATE TABLE sec.concepts (concept text PRIMARY KEY, unit text NOT NULL);
CREATE TABLE sec.filings (cik text REFERENCES sec.companies, accession text, PRIMARY KEY (cik, accession));
CREATE TABLE sec.facts (cik text, accession text, concept text REFERENCES sec.concepts,
    FOREIGN KEY (cik, accession) REFERENCES sec.filings);
INSERT INTO sec.concepts VALUES ('Assets', 'USD');
"""
# Annual values of 2022 to 2024 that the SE challenges use.
ANNUAL = """
WITH annual AS (
    SELECT f.*, d.form, d.filed, d.report_date
    FROM sec.facts f JOIN sec.filings d USING (cik, accession)
    WHERE f.taxonomy = 'us-gaap' AND f.concept IN ('Assets', 'NetIncomeLoss', 'EarningsPerShareDiluted')
      AND d.form IN ('10-K', '10-K/A') AND d.filed <= '2025-12-31'
      AND (f.period_start IS NULL OR f.period_end - f.period_start >= 350)
      AND f.period_end IN (SELECT report_date FROM sec.filings y WHERE y.cik = f.cik AND y.form = '10-K'
                           AND extract(year FROM y.report_date) BETWEEN 2022 AND 2024)
), versions AS (
    SELECT *, lag(value) OVER (PARTITION BY cik, concept, unit, period_start, period_end
                               ORDER BY filed, accession) AS previous FROM annual
)
"""


def population(snapshot):
    """Reconcile every fact with the two source products, without the loader."""
    expected, definitions = Counter(), {}
    for path in sorted((snapshot.directory / "companyfacts").iterdir()):
        facts = json.loads(path.read_bytes(), parse_float=Decimal)
        submissions = json.loads((snapshot.directory / "submissions" / path.name).read_bytes())
        recent = submissions["filings"]["recent"]
        position = {accession: index for index, accession in enumerate(recent["accessionNumber"])}
        for taxonomy, concepts in facts["facts"].items():
            for concept, details in concepts.items():
                definitions[taxonomy, concept] = details["label"] or None, details["description"] or None
                for unit, rows in details["units"].items():
                    for row in rows:
                        index = position.get(row["accn"])
                        listed = (None, None) if index is None else (
                            recent["reportDate"][index] or None, recent["primaryDocument"][index] or None)
                        expected[path.stem[3:], submissions["name"], taxonomy, concept, unit, row.get("start"),
                                 row["end"], row["val"], row.get("frame"), row["accn"], row["form"], row["filed"],
                                 row["fy"], row["fp"], *listed] += 1
    rows = postgres.query("""
        SELECT json_build_array(cik, entity_name, taxonomy, concept, unit, period_start, period_end, value, frame,
                                accession, form, filed, fiscal_year, fiscal_period, report_date, primary_document)
        FROM sec.facts JOIN sec.filings USING (cik, accession) JOIN sec.companies USING (cik);
    """)
    assert Counter(tuple(json.loads(row, parse_float=Decimal)) for row in rows.splitlines()) == expected
    assert expected.total() == STATISTICS["facts"]
    rows = postgres.query("SELECT json_build_array(taxonomy, concept, label, description) FROM sec.concepts;")
    assert {(t, c): (label, text) for t, c, label, text in map(json.loads, rows.splitlines())} == definitions

    assert postgres.query(ANNUAL + """
        SELECT count(*) = 39 AND count(DISTINCT accession) = 7
           AND count(DISTINCT (cik, concept, unit, period_start, period_end)) = 18
           AND count(DISTINCT (cik, period_end)) FILTER (WHERE period_end = report_date) = 6
           AND count(*) FILTER (WHERE value = previous) = 15 AND count(*) FILTER (WHERE value <> previous) = 6
           AND count(DISTINCT (cik, period_end)) FILTER (WHERE concept = 'NetIncomeLoss' AND filed <= '2024-12-31') = 5
           AND count(*) FILTER (WHERE cik = '0000040545' AND concept = 'NetIncomeLoss'
                                AND period_end = '2022-12-31') = 3
        FROM versions;
    """) == "t"


def rejected(action, message):
    try:
        action()
    except (ValueError, subprocess.CalledProcessError) as exc:
        assert message in (getattr(exc, "stderr", None) or str(exc))
    else:
        raise AssertionError(f"Falha esperada não ocorreu: {message}")


def verify_snapshot(snapshot_id):
    source = snapshots.read_snapshot("sec", snapshot_id, verify=True)
    with database(), TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        lab.start_postgres()
        postgres.query(FIRST_EDITION)  # the smaller tables of the first edition must be replaced
        assert sec.acquire(Namespace(inbox=source.directory)) == source.id
        result = sec.prepare(source.id)
        assert result == dict(snapshot_id=source.id, **STATISTICS)
        population(source)
        before = postgres.query(PUBLICATION)
        assert sec.prepare(source.id) == sec.validate() == result and postgres.query(PUBLICATION) == before

        inbox = Path(directory) / "inbox"
        copytree(source.directory, inbox)
        path = inbox / "companyfacts" / "CIK0000040545.json"
        original = path.read_bytes()
        data = json.loads(original)
        facts = data["facts"]["us-gaap"]["Assets"]["units"]["USD"]
        facts.append(facts[0])
        path.write_text(json.dumps(data))
        rejected(lambda: sec.prepare(sec.acquire(Namespace(inbox=inbox))), "duplicate key")
        facts.pop()
        facts[-1]["form"] = "10-X"
        path.write_text(json.dumps(data))
        rejected(lambda: sec.prepare(sec.acquire(Namespace(inbox=inbox))), "sem filing compatível")
        assert sec.validate() == result and postgres.query(PUBLICATION) == before

        postgres.query("UPDATE sec.facts SET value = value + 1 WHERE concept = 'Assets';")
        rejected(sec.validate, "Dados publicados divergem do snapshot")
    return result


def run():
    result = sec.validate()
    population(snapshots.read_snapshot("sec", result["snapshot_id"]))
    assert verify_snapshot(result["snapshot_id"]) == result
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="Verifica o snapshot em um banco descartável antes de instalá-lo.")
    args = parser.parse_args()
    print(verify_snapshot(args.snapshot) if args.snapshot else run())
    print("PASS: SEC fact comparison, PostgreSQL reproduction and rollback")
