"""Compare every series of mrts_full with the Census Bureau bulk CSV, offline."""

from argparse import ArgumentParser
from collections import Counter
import csv
from datetime import date, datetime
from io import TextIOWrapper
from itertools import groupby, product
from shutil import copytree
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from integration import database, lab
from real_data import mrts_full, postgres, snapshots


LAST_MONTH = date(2026, 8, 1)
# The bulk ZIP of 17/11/2026 stays in the snapshot of the first MRTS slice; its URL now serves later editions.
BULK_SNAPSHOT = "1ee7489b498041a765183685682c2e0693b9c6d11309b6e77b922dc186630fd8"
CATEGORIES = ("44000", "441", "444", "445", "447", "448", "452", "454")
MONTHS = [date(year, month, 1) for year, month in product(range(2018, 2025), range(1, 13))]


def reference():
    """Read sales from the bulk ZIP; suppressed values become None."""
    source = snapshots.read_snapshot("mrts", BULK_SNAPSHOT, verify=True)
    sections = {}
    with ZipFile(source.directory / "MRTS-mf.zip") as archive, archive.open("MRTS-mf.csv") as member:
        with TextIOWrapper(member, encoding="utf-8-sig", newline="") as stream:
            for nonempty, lines in groupby(csv.reader(stream), any):
                if nonempty:
                    name, = next(lines)
                    sections[name] = list(lines)
    categories = {index: code for index, code, *_ in sections["CATEGORIES"][1:]}
    periods = {index: datetime.strptime(label, "%b-%Y").date() for index, label in sections["TIME PERIODS"][1:]}
    sales_type, = (index for index, code, *_ in sections["DATA TYPES"][1:] if code == "SM")
    rows = {}
    for period, category, kind, error, _, adjusted, value in sections["DATA"][1:]:
        if (kind, error) == (sales_type, "0") and periods[period] <= LAST_MONTH:
            key = periods[period], categories[category], adjusted == "1"
            assert key not in rows
            rows[key] = None if value == "(S)" else int(value)
    return rows


def published_rows():
    rows = {}
    for line in postgres.query("SELECT month, category_code, seasonally_adjusted, sales_million_usd, missing_mark "
                               "FROM mrts_full.sales;").splitlines():
        month, category, adjusted, value, mark = line.split("|")
        rows[date.fromisoformat(month), category, adjusted == "t"] = int(value) if value else None, mark or None
    return rows


def compare(rows, expected):
    """Require equality except in months that the Census Bureau revised between the two editions."""
    assert {key[1:] for key in rows} == {key[1:] for key in expected} and not expected.keys() - rows.keys()
    differences = Counter()
    for key, (value, mark) in rows.items():
        month, _, adjusted = key
        if mark == "NA":  # the bulk file leaves these cells out
            assert key not in expected and month < date(2001, 1, 1)
        elif month in (date(2026, 7, 1), LAST_MONTH) or adjusted and date(2025, 8, 1) <= month <= date(2025, 10, 1):
            differences[f"{month:%Y-%m}"] += value != expected[key]
        else:
            assert (value is None) == (mark == "S") and value == expected[key], key
    return dict(sorted(differences.items()))


def population(rows):
    """Check that the MR challenges have varied answers in their slice: eight categories, 2018 to 2024."""
    assert (min(rows.values()), max(rows.values())) == (2_532, 671_589)
    december = date(2024, 12, 1)
    differences = [rows[december, code, True] - rows[december, code, False] for code in CATEGORIES]
    assert min(differences) < 0 < max(differences) and len(set(differences)) == 8

    patterns = {adjusted: sum(rows[date(year, 11, 1), code, adjusted] < rows[date(year, 12, 1), code, adjusted]
                             > rows[date(year + 1, 1, 1), code, adjusted]
                             for year, code in product(range(2018, 2024), CATEGORIES))
                for adjusted in (False, True)}
    assert 0 < patterns[True] < patterns[False] < 48

    opposite = set()
    for code, month in product(CATEGORIES, MONTHS[12:]):
        previous = month.replace(year=month.year - 1)
        raw = rows[month, code, False] - rows[previous, code, False]
        adjusted = rows[month, code, True] - rows[previous, code, True]
        if raw * adjusted < 0:
            opposite.add(raw > 0)
    assert opposite == {False, True}

    runs_by_category = {}
    boundary_run = False
    for code in CATEGORIES:
        declines = [rows[month, code, True] < rows[month.replace(year=month.year - 1), code, True]
                    for month in MONTHS[12:]]
        runs_by_category[code] = [sum(run) for decline, run in groupby(declines) if decline]
        boundary_run |= declines[0] or declines[-1]
    assert boundary_run and any(not runs for runs in runs_by_category.values())
    assert any(runs and runs.count(max(runs)) > 1 for runs in runs_by_category.values())
    assert max(length for runs in runs_by_category.values() for length in runs) > 1


def verify_snapshot(snapshot_id):
    source = snapshots.read_snapshot("mrts_full", snapshot_id, verify=True)
    expected = reference()
    with database(), TemporaryDirectory(prefix="mrts-full-") as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        copytree(source.directory, snapshots.dataset_root("mrts_full") / "snapshots" / source.id)
        lab.start_postgres()
        result = mrts_full.prepare(source.id)
        assert result == dict(snapshot_id=source.id, observation_rows=42_432, published=41_252, month_count=416,
                              category_count=64, adjusted_category_count=38)
        differences = compare(published_rows(), expected)
        publication = "SELECT snapshot_id, published_at FROM mrts_full.dataset;"
        before = postgres.query(publication)
        assert mrts_full.prepare(source.id) == mrts_full.validate() == result
        assert postgres.query(publication) == before

        # A failed replacement must keep the previous publication.
        postgres.query("""
            UPDATE mrts_full.dataset SET snapshot_id=repeat('0', 64);
            CREATE FUNCTION mrts_full.reject_test() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'Falha de inserção para teste'; END; $$;
            CREATE TRIGGER reject_test BEFORE INSERT ON mrts_full.sales
            FOR EACH STATEMENT EXECUTE FUNCTION mrts_full.reject_test();
        """)
        previous = postgres.query(publication), published_rows()
        try:
            mrts_full.prepare(source.id)
        except subprocess.CalledProcessError as exc:
            assert "Falha de inserção para teste" in exc.stderr
        else:
            raise AssertionError("A preparação ignorou a falha de inserção.")
        assert (postgres.query(publication), published_rows()) == previous
        postgres.query("DROP TRIGGER reject_test ON mrts_full.sales;")
        assert mrts_full.prepare(source.id) == result

        postgres.query("UPDATE mrts_full.sales SET sales_million_usd=sales_million_usd+1 WHERE month='1992-01-01';")
        try:
            mrts_full.validate()
        except subprocess.CalledProcessError as exc:
            assert "Dados publicados divergem do snapshot" in exc.stderr
        else:
            raise AssertionError("A validação aceitou alterações nos dados publicados.")
    return dict(result, revised_between_editions=differences)


def run():
    result = mrts_full.validate()
    rows = published_rows()
    compare(rows, reference())
    population({(month, code, adjusted): rows[month, code, adjusted][0]
                for month, code, adjusted in product(MONTHS, CATEGORIES, (False, True))})
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="Verifica o snapshot em um banco descartável antes de instalá-lo.")
    args = parser.parse_args()
    print(verify_snapshot(args.snapshot) if args.snapshot else run())
    print("PASS: MRTS complete series against the bulk CSV")
