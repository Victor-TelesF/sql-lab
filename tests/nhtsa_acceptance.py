"""Reconcile the DOT campaign export with the NHTSA product file offline."""

from argparse import ArgumentParser, Namespace
from collections import Counter, defaultdict
import csv
from datetime import date
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

from integration import database, lab
from real_data import nhtsa, postgres, snapshots


PUBLICATION = "SELECT snapshot_id, published_at, manifest FROM nhtsa.dataset;"
TYPES = {"V": "Vehicle", "E": "Equipment", "T": "Tire", "C": "Child Seat"}


def reference(directory):
    metadata = json.loads((directory / "dot-metadata.json").read_text(encoding="utf-8"))
    assert metadata["id"] == "6axg-epim"
    assert metadata["license"]["name"] == "Public Domain U.S. Government"
    assert metadata["license"]["termsLink"] == "https://www.usa.gov/government-works"

    product_rows = 0
    products = defaultdict(set)
    with ZipFile(directory / "FLAT_RCL_POST_2010.zip") as archive:
        with archive.open("FLAT_RCL_POST_2010.txt") as stream:
            for line in stream:
                fields = line.rstrip(b"\r\n").split(b"\t")
                assert len(fields) == 29
                if fields[15].startswith(b"2024"):
                    product_rows += 1
                    campaign, component, maker, kind, units, day = (
                        fields[index].decode("utf-8") for index in (1, 6, 7, 10, 11, 15)
                    )
                    products[campaign].add((date.fromisoformat(day), TYPES[kind], maker.strip(),
                                            int(units), component.partition(":")[0].strip()))
    assert product_rows == 35_882

    rows = {}
    date_deltas = Counter()
    manufacturer_differences = 0
    with (directory / "dot-2024.csv").open(encoding="utf-8", newline="") as stream:
        for entry in csv.DictReader(stream):
            campaign = entry["nhtsa_id"]
            assert campaign not in rows
            day = date.fromisoformat(entry["report_received_date"][:10])
            kind, maker, component = (entry[name] for name in ("recall_type", "manufacturer", "component"))
            units = int(entry["potentially_affected"])
            (other_day, other_kind, other_maker, other_units), = {row[:4] for row in products[campaign]}
            assert (kind, units) == (other_kind, other_units)
            assert component in {row[4] for row in products[campaign]}
            date_deltas[(day - other_day).days] += 1
            manufacturer_differences += maker != other_maker
            rows[campaign] = [campaign, day.isoformat(), kind, maker, units, component]

    assert rows.keys() == products.keys()
    assert date_deltas == {0: 1061, 1: 12}
    assert manufacturer_differences == 41
    assert sum(len({row[4] for row in group}) > 1 for group in products.values()) == 146
    assert Counter(row[2] for row in rows.values()) == {"Vehicle": 950, "Equipment": 109, "Tire": 12, "Child Seat": 2}
    return [rows[campaign] for campaign in sorted(rows)]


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


def published_rows():
    return json.loads(postgres.query("""
        SELECT json_agg(json_build_array(campaign_id, received_on, recall_type, manufacturer,
                                        potential_units, component) ORDER BY campaign_id)
        FROM nhtsa.campaigns;
    """))


def verify_snapshot(snapshot_id):
    source = snapshots.read_snapshot("nhtsa", snapshot_id, verify=True)
    expected = reference(source.directory)
    challenge_coverage(expected)
    check = TestCase()

    with database(), TemporaryDirectory(prefix="nhtsa-") as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        assert nhtsa.acquire(Namespace(from_directory=source.directory)) == snapshot_id
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        result = nhtsa.prepare(snapshot_id)
        assert result == {"snapshot_id": snapshot_id, "campaign_rows": 1073}
        assert nhtsa.validate() == result and published_rows() == expected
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
        assert postgres.query(PUBLICATION) == publication and published_rows() == expected

        postgres.query("""
            UPDATE nhtsa.dataset SET snapshot_id=repeat('0',64);
            UPDATE nhtsa.campaigns SET potential_units=potential_units+1 WHERE campaign_id='24C001000';
            CREATE FUNCTION nhtsa.reject_test() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'NHTSA insertion failure'; END $$;
            CREATE TRIGGER reject_test BEFORE INSERT ON nhtsa.campaigns
            FOR EACH STATEMENT EXECUTE FUNCTION nhtsa.reject_test();
        """)
        previous = postgres.query(PUBLICATION), published_rows()
        with check.assertRaises(subprocess.CalledProcessError) as failure:
            nhtsa.prepare(snapshot_id)
        assert "NHTSA insertion failure" in failure.exception.stderr
        assert (postgres.query(PUBLICATION), published_rows()) == previous

        postgres.query("DROP TRIGGER reject_test ON nhtsa.campaigns;")
        assert nhtsa.prepare(snapshot_id) == result and published_rows() == expected
        postgres.query("UPDATE nhtsa.campaigns SET potential_units=potential_units+1 WHERE campaign_id='24C001000';")
        with check.assertRaises(subprocess.CalledProcessError) as failure:
            nhtsa.validate()
        assert "Dados publicados divergem do snapshot em nhtsa.campaigns" in failure.exception.stderr
    return result


def run():
    result = nhtsa.validate()
    source = snapshots.read_snapshot("nhtsa", result["snapshot_id"], verify=True)
    assert published_rows() == reference(source.directory)
    assert verify_snapshot(source.id) == result
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--snapshot", help="Conferir em banco descartável antes da instalação.")
    group.add_argument("--reference", type=Path, help="Comparar os arquivos do piloto offline.")
    args = parser.parse_args()
    if args.reference:
        expected = reference(args.reference)
        challenge_coverage(expected)
        print(f"PASS: {len(expected)} campanhas conferidas com os dois arquivos oficiais")
    else:
        print(verify_snapshot(args.snapshot) if args.snapshot else run())
