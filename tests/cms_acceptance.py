"""Check the published CMS data from both copies of the official API response."""

import csv
from datetime import datetime
from decimal import Decimal
import json
from shutil import copyfile, copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch

from real_data import cms, snapshots


def reference(result):
    source = snapshots.read_snapshot("cms", result["snapshot_id"], verify=True)
    with (source.directory / "general-payments.csv").open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream, strict=True))
    pages = sorted(source.directory.glob("page-*.json"))
    assert len(pages) == 6
    api_records = []
    for page, length in zip(pages, (500, 500, 500, 500, 500, 70), strict=True):
        payload = json.loads(page.read_bytes())
        assert payload["count"] == 2570
        assert payload["query"]["offset"] == len(api_records)
        assert payload["query"]["resources"] == [
            {"id": "93b512a7-7f65-539b-9e20-bbcc535750bd", "alias": "t"},
        ]
        assert len(payload["results"]) == length
        api_records.extend(payload["results"])
    assert [{name.lower(): value for name, value in row.items()} for row in records] == api_records

    converters = {
        "Program_Year": int,
        "Date_of_Payment": lambda value: datetime.strptime(value, "%m/%d/%Y").date(),
        "Payment_Publication_Date": lambda value: datetime.strptime(value, "%m/%d/%Y").date(),
        "Total_Amount_of_Payment_USDollars": Decimal,
        "Number_of_Payments_Included_in_Total_Amount": int,
    }
    expected = [
        tuple((converters[name](value) if name in converters else value or None)
              for name, value in record.items())
        for record in records
    ]
    with cms.connect() as db:
        actual = db.sql("SELECT * FROM cms_general_payments ORDER BY record_id").fetchall()
    assert actual == sorted(expected, key=lambda row: row[0])


def population():
    with cms.connect() as db:
        assert db.execute("""
            SELECT count(DISTINCT month(payment_date)), count(DISTINCT payer_id),
                   count(DISTINCT payment_nature), count(DISTINCT recipient_profile_id),
                   count(DISTINCT teaching_hospital_id), count(*) FILTER (WHERE recipient_profile_id IS NULL),
                   count(*) FILTER (WHERE teaching_hospital_id IS NULL),
                   count(*), sum(payment_count), sum(amount_usd)
            FROM cms_general_payments
        """).fetchall() == [(12, 277, 13, 533, 2, 28, 2542, 2570, 2580, Decimal("1465949.74"))]
        assert db.sql("""
            SELECT recipient_type, count(*), count(DISTINCT payer_id), count(DISTINCT month(payment_date))
            FROM cms_general_payments GROUP BY 1 ORDER BY 1
        """).fetchall() == [
            ("Covered Recipient Non-Physician Practitioner", 422, 88, 12),
            ("Covered Recipient Physician", 2120, 253, 12),
            ("Covered Recipient Teaching Hospital", 28, 21, 11),
        ]
        assert db.sql("""
            SELECT change_type, count(*) FROM cms_general_payments GROUP BY 1 ORDER BY 1
        """).fetchall() == [("CHANGED", 155), ("NEW", 128), ("UNCHANGED", 2287)]
        assert len(db.sql("""
            SELECT payment_nature FROM cms_general_payments GROUP BY 1
            HAVING count(*) >= 20 AND count(DISTINCT change_type) = 3
        """).fetchall()) == 4


def reproduction(result):
    source = snapshots.read_snapshot("cms", result["snapshot_id"], verify=True)
    with TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        root = snapshots.dataset_root("cms")
        copytree(source.directory, root / "snapshots" / source.id)
        assert cms.prepare(source.id) == result
        pointer = root / "current"
        published_at = pointer.stat().st_mtime_ns
        assert cms.prepare(source.id) == result
        assert pointer.stat().st_mtime_ns == published_at

        def changed_file(staging):
            for entry in source.files:
                path = staging / entry["name"]
                copyfile(source.directory / entry["name"], path)
                if path.suffix == ".csv":
                    path.write_bytes(path.read_bytes().replace(b",175.14,", b",975.14,", 1))
                    checksum = snapshots.sha256(path)
                    assert checksum != entry["sha256"]
                    entry = dict(entry, sha256=checksum, bytes=path.stat().st_size)
                yield entry

        candidate = snapshots.acquire("cms", source.parameters, changed_file)
        try:
            cms.prepare(candidate)
        except ValueError as exc:
            assert "diverge da publicação" in str(exc)
        else:
            raise AssertionError("O CMS aceitou um CSV diferente da versão validada.")
        assert pointer.stat().st_mtime_ns == published_at and cms.validate() == result

        path = root / "prepared" / source.id / "general-payments.parquet"
        changed = path.with_name("changed.parquet")
        with cms.connect() as db:
            db.sql("""
                SELECT * REPLACE ((amount_usd + 1)::DECIMAL(15,2) AS amount_usd)
                FROM cms_general_payments
            """).write_parquet(str(changed))
        changed.replace(path)
        try:
            cms.validate()
        except ValueError as exc:
            assert "divergem do CSV" in str(exc)
        else:
            raise AssertionError("O CMS aceitou um Parquet com valores alterados.")


def run():
    result = cms.validate()
    reference(result)
    population()
    reproduction(result)
    return result


if __name__ == "__main__":
    print(run())
    print("PASS: CMS source coverage, offline reproduction and rejection of divergent data")
