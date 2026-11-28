"""Check every MRTS observation against the Census Bureau bulk CSV offline."""

from argparse import ArgumentParser, Namespace
import csv
from datetime import date, datetime
from io import TextIOWrapper
from itertools import groupby, product
from shutil import copyfile, copytree
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from integration import database, lab
from real_data import mrts, postgres, snapshots


CATEGORIES = ("44000", "441", "444", "445", "447", "448", "452", "454")
MONTHS = [date(year, month, 1) for year, month in product(range(2018, 2025), range(1, 13))]
WORKBOOK = "benchsales26.xlsx"
BULK = "MRTS-mf.zip"


def reference(snapshot):
    sections = {}
    with ZipFile(snapshot.directory / BULK) as archive, archive.open("MRTS-mf.csv") as member:
        with TextIOWrapper(member, encoding="utf-8-sig", newline="") as stream:
            for nonempty, lines in groupby(csv.reader(stream), any):
                if nonempty:
                    name, = next(lines)
                    assert name not in sections
                    sections[name] = list(lines)

    _, timestamp = sections["DATA UPDATED ON"][0]
    assert timestamp.strip() == "17-Nov-26 09:01:25 EST"
    categories = {index: code for index, code, *_ in sections["CATEGORIES"][1:] if code in CATEGORIES}
    periods = {index: datetime.strptime(label, "%b-%Y").date()
               for index, label in sections["TIME PERIODS"][1:]}
    sales_type, = (index for index, code, _, unit in sections["DATA TYPES"][1:]
                   if (code, unit) == ("SM", "MLN$"))
    country, = (index for index, code, _ in sections["GEO LEVELS"][1:] if code == "US")
    assert sections["DATA"][0] == ["per_idx", "cat_idx", "dt_idx", "et_idx", "geo_idx", "is_adj", "val"]

    rows = {}
    months = set(MONTHS)
    for period, category, kind, error, geography, adjusted, value in sections["DATA"][1:]:
        if (kind, error, geography) != (sales_type, "0", country):
            continue
        if periods[period] not in months or category not in categories:
            continue
        assert adjusted in ("0", "1") and value.isascii() and value.isdecimal()
        key = periods[period], categories[category], adjusted == "1"
        assert key not in rows and int(value) > 0
        rows[key] = int(value)
    assert rows.keys() == set(product(MONTHS, CATEGORIES, (False, True)))
    return rows


def published_rows():
    rows = {}
    data = postgres.query("SELECT month, category_code, seasonally_adjusted, sales_million_usd FROM mrts.sales;")
    for line in data.splitlines():
        month, category, adjusted, value = line.split("|")
        key = date.fromisoformat(month), category, {"t": True, "f": False}[adjusted]
        assert key not in rows
        rows[key] = int(value)
    return rows


def population(rows):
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
    source = snapshots.read_snapshot("mrts", snapshot_id, verify=True)
    expected = reference(source)
    population(expected)
    with database(), TemporaryDirectory(prefix="mrts-") as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        target = snapshots.dataset_root("mrts") / "snapshots" / source.id
        copytree(source.directory, target)
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        result = mrts.prepare(source.id)
        assert result == dict(snapshot_id=source.id, observation_rows=1_344,
                              month_count=84, category_count=8, adjustment_count=2)
        assert mrts.validate() == result and published_rows() == expected
        publication = "SELECT snapshot_id, published_at FROM mrts.dataset;"
        before = postgres.query(publication)
        assert mrts.prepare(source.id) == result and postgres.query(publication) == before

        changed = target / BULK
        with changed.open("ab") as stream:
            stream.write(b"\n")
        try:
            mrts.prepare(source.id)
        except ValueError as exc:
            assert "Arquivo divergente do manifesto" in str(exc)
        else:
            raise AssertionError("A preparação aceitou um ZIP com checksum divergente.")
        try:
            mrts.acquire(Namespace(from_directory=target))
        except ValueError as exc:
            assert "fora da edição fixada" in str(exc)
        else:
            raise AssertionError("A aquisição aceitou um ZIP fora da edição fixada.")
        copyfile(source.directory / BULK, changed)

        # Stand in for a previous publication so the replacement path runs with the pinned snapshot.
        postgres.query("""
            UPDATE mrts.dataset SET snapshot_id=repeat('0', 64),
                manifest=jsonb_set(manifest, '{snapshot_id}', to_jsonb(repeat('0', 64)));
            UPDATE mrts.sales SET sales_million_usd=sales_million_usd+1 WHERE month='2024-12-01';
            CREATE FUNCTION mrts.reject_test() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'Falha de inserção para teste'; END; $$;
            CREATE TRIGGER reject_test BEFORE INSERT ON mrts.sales
            FOR EACH STATEMENT EXECUTE FUNCTION mrts.reject_test();
        """)
        previous = postgres.query(publication), postgres.published("mrts"), published_rows()
        try:
            mrts.prepare(source.id)
        except subprocess.CalledProcessError as exc:
            assert "Falha de inserção para teste" in exc.stderr
        else:
            raise AssertionError("A preparação ignorou a falha de inserção.")
        assert (postgres.query(publication), postgres.published("mrts"), published_rows()) == previous

        postgres.query("DROP TRIGGER reject_test ON mrts.sales;")
        assert mrts.prepare(source.id) == result and published_rows() == expected
        postgres.query("UPDATE mrts.sales SET sales_million_usd=sales_million_usd+1 WHERE month='2024-12-01';")
        try:
            mrts.validate()
        except subprocess.CalledProcessError as exc:
            assert "Dados publicados divergem do snapshot" in exc.stderr
        else:
            raise AssertionError("A validação aceitou alterações nos dados publicados.")
    return result


def run():
    result = mrts.validate()
    source = snapshots.read_snapshot("mrts", result["snapshot_id"], verify=True)
    assert published_rows() == reference(source)
    assert verify_snapshot(source.id) == result
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="Verifica o snapshot em um banco descartável antes de instalá-lo.")
    args = parser.parse_args()
    print(verify_snapshot(args.snapshot) if args.snapshot else run())
    print("PASS: MRTS bulk CSV comparison, PostgreSQL reproduction and rollback")
