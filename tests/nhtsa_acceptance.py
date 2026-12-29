"""Compare the published recalls with an independent DuckDB reading and with the DOT campaign export."""

from argparse import ArgumentParser, Namespace
from collections import Counter, defaultdict
import csv
from datetime import date
import json
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

import duckdb

from integration import database, lab
from real_data import nhtsa, postgres, snapshots


PUBLICATION = "SELECT snapshot_id, published_at, manifest FROM nhtsa.dataset;"
# Position of each published column in the 29 fields of RCL.txt, except the derived campaign component.
CAMPAIGN_FIELDS = dict(
    campaign_id=2, received_on=16, recall_type=11, manufacturer=8, potential_units=12, defect_summary=20,
    consequence_summary=21, corrective_action=22, notes=23, do_not_drive=28, park_outside=29, initiated_by=14,
    manufacturer_campaign_number=6, owners_notified_on=13, record_created_on=17, regulation_part=18, safety_standard=19,
)
PRODUCT_FIELDS = dict(
    record_id=1, campaign_id=2, make=3, model=4, model_year=5, component=7, product_manufacturer=15,
    production_began_on=9, production_ended_on=10, part_name=25, part_description=26, part_number=27,
)
DATES = {"received_on", "owners_notified_on", "record_created_on", "production_began_on", "production_ended_on"}
FLAGS = {"do_not_drive", "park_outside"}
OLD_STRUCTURE = """
CREATE SCHEMA nhtsa;
CREATE TABLE nhtsa.dataset (singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton), snapshot_id text NOT NULL,
                            manifest jsonb NOT NULL, published_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE nhtsa.campaigns (campaign_id text PRIMARY KEY, received_on date NOT NULL, recall_type text NOT NULL,
                              manufacturer text NOT NULL, potential_units integer NOT NULL, component text NOT NULL);
INSERT INTO nhtsa.dataset (snapshot_id, manifest) VALUES ('old', '{}');
INSERT INTO nhtsa.campaigns VALUES ('24C001000', '2024-01-10', 'Child Seat', 'Test', 1, 'CHILD SEAT');
"""


def digest_query(relation, expressions, key):
    """One MD5 per column over every row in key order, as text."""
    columns = ", ".join(f"md5(string_agg(coalesce({expression}, '~'), chr(10) ORDER BY {key})) AS {name}"
                        for name, expression in expressions.items())
    return f"SELECT count(*) AS total, {columns} FROM {relation}"


def published_digests():
    result = {}
    for table, fields, key in (("campaigns", CAMPAIGN_FIELDS, 'campaign_id COLLATE "C"'),
                               ("products", PRODUCT_FIELDS, "record_id")):
        names = [*fields, "component"] if table == "campaigns" else fields
        expressions = {name: f"to_char({name}, 'YYYYMMDD')" if name in DATES
                       else f"CASE WHEN {name} THEN 'Yes' ELSE 'No' END" if name in FLAGS
                       else f"{name}::text" for name in names}
        result[table] = json.loads(postgres.query(
            f"SELECT row_to_json(t) FROM ({digest_query(f'nhtsa.{table}', expressions, key)}) t;"))
    return result


def reference_digests(directory):
    """Read the flat file with DuckDB and digest the same columns."""
    with TemporaryDirectory(prefix="nhtsa-flat-") as target, ZipFile(directory / "FLAT_RCL_POST_2010.zip") as archive:
        path = archive.extract("FLAT_RCL_POST_2010.txt", target)
        connection = duckdb.connect()
        types = ", ".join(f"'f{number}': 'VARCHAR'" for number in range(1, 30))
        connection.execute(f"""
            CREATE TABLE flat AS SELECT * FROM read_csv(?, delim='\t', header=false, quote='', escape='',
                strict_mode=true, max_line_size=20000, columns={{{types}}})
        """, [path])
        connection.execute(f"""
            CREATE TABLE products AS SELECT {', '.join(
                f"nullif(trim(f{number}), '') AS {name}" for name, number in PRODUCT_FIELDS.items())} FROM flat;
            UPDATE products SET model_year = NULL WHERE model_year = '9999';
            CREATE TABLE campaigns AS SELECT DISTINCT {', '.join(
                f"nullif(trim(f{number}), '') AS {name}" for name, number in CAMPAIGN_FIELDS.items())} FROM flat;
            UPDATE campaigns SET recall_type = CASE recall_type WHEN 'V' THEN 'Vehicle' WHEN 'E' THEN 'Equipment'
                WHEN 'T' THEN 'Tire' WHEN 'C' THEN 'Child Seat' END;
            ALTER TABLE campaigns ADD COLUMN component VARCHAR;
            UPDATE campaigns SET component = main.component FROM (
                SELECT campaign_id, arg_min(category, regexp_replace(category, '[^A-Z0-9]', '', 'g')) AS component
                FROM (SELECT campaign_id, trim(split_part(component, ':', 1)) AS category FROM products) GROUP BY 1
            ) AS main WHERE campaigns.campaign_id = main.campaign_id;
        """)
        result = {}
        for table, fields, key in (("campaigns", [*CAMPAIGN_FIELDS, "component"], "campaign_id"),
                                   ("products", PRODUCT_FIELDS, "record_id::integer")):
            cursor = connection.execute(digest_query(table, {name: name for name in fields}, key))
            result[table] = dict(zip([column[0] for column in cursor.description], cursor.fetchone()))
        connection.close()
    return result


def compare_dot(directory, published):
    """Check the 2024 campaigns against the DOT portal, which published the first edition of this source."""
    metadata = json.loads((directory / "dot-metadata.json").read_text(encoding="utf-8"))
    assert metadata["id"] == "6axg-epim"
    assert metadata["license"]["name"] == "Public Domain U.S. Government"
    assert metadata["license"]["termsLink"] == "https://www.usa.gov/government-works"
    current = {row[0]: row[1:] for row in published}
    date_deltas, manufacturer_differences, seen = Counter(), 0, set()
    with (directory / "dot-2024.csv").open(encoding="utf-8", newline="") as stream:
        for entry in csv.DictReader(stream):
            campaign = entry["nhtsa_id"]
            assert campaign not in seen
            seen.add(campaign)
            day, kind, maker, units, component = current[campaign]
            assert (kind, units, component) == (entry["recall_type"], int(entry["potentially_affected"]), entry["component"])
            date_deltas[(date.fromisoformat(entry["report_received_date"][:10]) - date.fromisoformat(day)).days] += 1
            manufacturer_differences += maker != entry["manufacturer"]
    assert seen == current.keys()
    assert date_deltas == {0: 1061, 1: 12}
    assert manufacturer_differences == 41
    assert Counter(row[2] for row in published) == {"Vehicle": 950, "Equipment": 109, "Tire": 12, "Child Seat": 2}


def challenge_coverage(rows):
    months_by_kind = defaultdict(set)
    vehicle_counts, vehicle_units = Counter(), Counter()
    vehicle_months = defaultdict(set)
    units_by_kind = defaultdict(Counter)
    for _, day, kind, maker, units, component in rows:
        month = date.fromisoformat(day).month
        months_by_kind[kind].add(month)
        units_by_kind[kind][maker] += units
        if kind == "Vehicle":
            vehicle_counts[component] += 1
            vehicle_units[component] += units
            vehicle_months[component].add(month)
    assert months_by_kind["Vehicle"] == set(range(1, 13))
    assert 0 < len(months_by_kind["Child Seat"]) < 12
    leaders = [{name for name in sorted(values, key=lambda name: (-values[name], name))[:5]}
               for values in (vehicle_counts, vehicle_units)]
    assert 0 < len(leaders[0] & leaders[1]) < 5
    assert any({month, month + 1, month + 2} <= months
               for months in vehicle_months.values() for month in months)
    assert any(max(values.values()) * 2 < sum(values.values()) for values in units_by_kind.values())
    assert any(max(values.values()) * 2 >= sum(values.values()) for values in units_by_kind.values())


def published_2024():
    return json.loads(postgres.query("""
        SELECT json_agg(json_build_array(campaign_id, received_on, recall_type, manufacturer,
                                        potential_units, component) ORDER BY campaign_id)
        FROM nhtsa.campaigns WHERE received_on >= '2024-01-01' AND received_on < '2025-01-01';
    """))


def check_published(directory, expected):
    assert published_digests() == expected
    rows = published_2024()
    compare_dot(directory, rows)
    challenge_coverage(rows)


def verify_snapshot(snapshot_id):
    source = snapshots.read_snapshot("nhtsa", snapshot_id, verify=True)
    expected = reference_digests(source.directory)
    check = TestCase()

    with database(), TemporaryDirectory(prefix="nhtsa-") as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        assert nhtsa.acquire(Namespace(from_directory=source.directory)) == snapshot_id
        lab.start_postgres()
        # Replacing the first edition is atomic: a dependent object blocks it and keeps the old table.
        postgres.query(OLD_STRUCTURE + "CREATE VIEW nhtsa.dependent AS SELECT * FROM nhtsa.campaigns;")
        with check.assertRaises(subprocess.CalledProcessError) as failure:
            nhtsa.prepare(snapshot_id)
        assert "nhtsa.dependent" in failure.exception.stderr
        assert postgres.query("SELECT (SELECT snapshot_id FROM nhtsa.dataset), count(*) FROM nhtsa.campaigns;") == "old|1"
        postgres.query("DROP VIEW nhtsa.dependent;")

        result = nhtsa.prepare(snapshot_id)
        assert result == {"snapshot_id": snapshot_id, "campaign_rows": 15_435, "product_rows": 248_698}
        check_published(source.directory, expected)
        publication = postgres.query(PUBLICATION)
        assert nhtsa.prepare(snapshot_id) == result and postgres.query(PUBLICATION) == publication

        copy = snapshots.read_snapshot("nhtsa", snapshot_id).directory
        original = (copy / "dot-2024.csv").read_bytes()
        (copy / "dot-2024.csv").write_bytes(original + b"\n")
        with check.assertRaisesRegex(ValueError, "Arquivo divergente do manifesto"):
            nhtsa.prepare(snapshot_id)
        with check.assertRaisesRegex(ValueError, "Arquivo fora da edição"):
            nhtsa.acquire(Namespace(from_directory=copy))
        (copy / "dot-2024.csv").write_bytes(original)

        postgres.query("""
            UPDATE nhtsa.dataset SET snapshot_id=repeat('0',64);
            CREATE FUNCTION nhtsa.reject_test() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'NHTSA insertion failure'; END $$;
            CREATE TRIGGER reject_test BEFORE INSERT ON nhtsa.products
            FOR EACH STATEMENT EXECUTE FUNCTION nhtsa.reject_test();
        """)
        previous = postgres.query(PUBLICATION)
        with check.assertRaises(subprocess.CalledProcessError) as failure:
            nhtsa.prepare(snapshot_id)
        assert "NHTSA insertion failure" in failure.exception.stderr
        assert postgres.query(PUBLICATION) == previous and published_digests() == expected

        postgres.query("DROP TRIGGER reject_test ON nhtsa.products;")
        assert nhtsa.prepare(snapshot_id) == result and published_digests() == expected
        for change, relation in (
            ("UPDATE nhtsa.products SET model=model || 'x' WHERE record_id=(SELECT min(record_id) FROM nhtsa.products);", "products"),
            ("UPDATE nhtsa.campaigns SET defect_summary=defect_summary || 'x' WHERE campaign_id='24C001000';", "campaigns"),
        ):
            postgres.query(change)
            with check.assertRaises(subprocess.CalledProcessError) as failure:
                nhtsa.validate()
            assert f"Dados publicados divergem do snapshot em nhtsa.{relation}" in failure.exception.stderr
            postgres.query("UPDATE nhtsa.dataset SET snapshot_id=repeat('0',64);")
            nhtsa.prepare(snapshot_id)
    return result


def run():
    result = nhtsa.validate()
    source = snapshots.read_snapshot("nhtsa", result["snapshot_id"], verify=True)
    check_published(source.directory, reference_digests(source.directory))
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="Conferir em banco descartável antes da instalação.")
    args = parser.parse_args()
    print(verify_snapshot(args.snapshot) if args.snapshot else run())
    print("PASS: NHTSA campaigns and products against DuckDB and the DOT export")
