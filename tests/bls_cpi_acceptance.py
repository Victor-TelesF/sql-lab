"""Check each published month against the December 2024 BLS supplement."""

from argparse import ArgumentParser, Namespace
import csv
from datetime import date
from decimal import Decimal
from itertools import groupby
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from integration import database, lab
from real_data import bls_cpi, postgres, snapshots


PUBLICATION = "SELECT snapshot_id, published_at, manifest FROM bls_cpi.dataset;"


def reference(source):
    with (source.directory / "bls-202412-monthly.csv").open(newline="") as stream:
        reader = csv.reader(stream)
        assert next(reader) == "year jan feb mar apr may jun jul aug sep oct nov dec".split()
        rows = {}
        for year, *levels in reader:
            assert len(levels) == 12
            for month, level in enumerate(levels, 1):
                day = date(int(year), month, 1)
                assert day not in rows
                rows[day] = Decimal(level)
    assert set(rows) == {date(year, month, 1) for year in range(2015, 2025) for month in range(1, 13)}
    return rows


def published_rows():
    records = postgres.query("SELECT month, index_value FROM bls_cpi.observations ORDER BY month;")
    return [(date.fromisoformat(month), Decimal(value))
            for month, value in (line.split("|") for line in records.splitlines())]


def challenge_coverage(rows):
    levels = [rows[month] for month in sorted(rows)]
    assert all(min(levels[i:i+12]) < max(levels[i:i+12]) for i in range(0, 120, 12))
    assert any(levels[i+11] < max(levels[i:i+12]) for i in range(0, 120, 12))
    above = [level > prior * Decimal("1.05") for level, prior in zip(levels[12:], levels[:-12], strict=True)]
    assert len(above) == 108 and 0 < sum(above) < len(above)
    below_peak = [value < max(levels[:i+1]) for i, value in enumerate(levels)]
    runs = [len(list(group)) for below, group in groupby(below_peak) if below]
    assert len(runs) > 1 and max(runs) > 1 and below_peak[-1]


def verify_snapshot(snapshot_id):
    source = snapshots.read_snapshot("bls_cpi", snapshot_id, verify=True)
    expected = reference(source)
    challenge_coverage(expected)
    check = TestCase()
    with database(), TemporaryDirectory(prefix="bls-cpi-") as tmp, patch.dict("os.environ", SQL_LAB_DATA_ROOT=tmp):
        assert bls_cpi.acquire(Namespace(from_directory=source.directory)) == source.id
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        result = bls_cpi.prepare(source.id)
        assert result == {"snapshot_id": source.id, "observation_rows": 120}
        assert bls_cpi.validate() == result and published_rows() == sorted(expected.items())
        publication = postgres.query(PUBLICATION)
        assert bls_cpi.prepare(source.id) == result and postgres.query(PUBLICATION) == publication

        copy = Path(tmp) / "bls_cpi" / "snapshots" / source.id
        original = (copy / "index.json").read_bytes()
        (copy / "index.json").write_bytes(original + b"\n")
        with check.assertRaisesRegex(ValueError, "Arquivo divergente do manifesto"):
            bls_cpi.prepare(source.id)
        with check.assertRaisesRegex(ValueError, "Arquivo fora da edição"):
            bls_cpi.acquire(Namespace(from_directory=copy))
        (copy / "index.json").write_bytes(original)
        assert postgres.query(PUBLICATION) == publication

        # Simulate an older edition and a failed insert after TRUNCATE in the disposable database.
        postgres.query("""
            UPDATE bls_cpi.dataset SET snapshot_id=repeat('0',64),
                manifest=jsonb_set(manifest,'{snapshot_id}',to_jsonb(repeat('0',64)));
            UPDATE bls_cpi.observations SET index_value=index_value+1 WHERE month='2024-12-01';
            CREATE FUNCTION bls_cpi.reject_test() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'CPI insertion failure'; END $$;
            CREATE TRIGGER reject_test BEFORE INSERT ON bls_cpi.observations
            FOR EACH STATEMENT EXECUTE FUNCTION bls_cpi.reject_test();
        """)
        previous = postgres.query(PUBLICATION), published_rows()
        with check.assertRaises(subprocess.CalledProcessError) as failure:
            bls_cpi.prepare(source.id)
        assert "CPI insertion failure" in failure.exception.stderr
        assert (postgres.query(PUBLICATION), published_rows()) == previous

        postgres.query("DROP TRIGGER reject_test ON bls_cpi.observations;")
        assert bls_cpi.prepare(source.id) == result and published_rows() == sorted(expected.items())
        postgres.query("UPDATE bls_cpi.observations SET index_value=index_value+0.001 WHERE month='2024-12-01';")
        with check.assertRaises(subprocess.CalledProcessError) as failure:
            bls_cpi.validate()
        assert "Dados publicados divergem do snapshot" in failure.exception.stderr
    return result


def run():
    result = bls_cpi.validate()
    source = snapshots.read_snapshot("bls_cpi", result["snapshot_id"], verify=True)
    assert published_rows() == sorted(reference(source).items())
    assert verify_snapshot(source.id) == result
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="Conferir em banco descartável antes da instalação.")
    args = parser.parse_args()
    print(verify_snapshot(args.snapshot) if args.snapshot else run())
