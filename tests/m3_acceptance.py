"""Compare the installed M3 bulk data with the three official historical workbooks."""

from argparse import ArgumentParser, Namespace
from collections import Counter
from datetime import date
from itertools import groupby, product
from shutil import copyfile
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

from python_calamine import CalamineWorkbook

from integration import database, lab
from real_data import m3, postgres, snapshots


CATEGORIES = ("MTM", "MDM", "MNM", "31S", "32S", "33S", "34S", "36S")
YEARS = range(2018, 2026)
MONTHS = tuple(date(year, month, 1) for year, month in product(YEARS, range(1, 13)))
WORKBOOKS = (
    ("naicsvsp.xlsx", "m3-outp-vsp"),
    ("naicsnop.xlsx", "m3-outp-nop"),
    ("naicsinvp.xlsx", "m3-outp-invp"),
)
WORKBOOK_MEASURES = {"VS", "NO", "TI", "MI", "WI", "FI"}
FIRST_EDITION = """
CREATE SCHEMA m3;
CREATE TABLE m3.dataset (singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton), snapshot_id text NOT NULL,
    manifest jsonb NOT NULL, published_at timestamptz NOT NULL DEFAULT now());
INSERT INTO m3.dataset (snapshot_id, manifest) VALUES (repeat('1', 64), '{}');
CREATE TABLE m3.observations (month date, category_code text CHECK (category_code IN ('MTM', '31S')),
    measure_code text, seasonally_adjusted boolean, value_million_usd integer);
INSERT INTO m3.observations VALUES ('2018-01-01', 'MTM', 'VS', true, 1);
"""
ADJUSTMENT = {"U": False, "A": True}
PUBLICATION = "SELECT snapshot_id, published_at FROM m3.dataset;"


def reference(snapshot):
    """Read every series of the workbooks, which cover all dollar measures except unfilled orders."""
    observations = {}
    for name, sheet_name in WORKBOOKS:
        with CalamineWorkbook.from_path(snapshot.directory / name) as workbook:
            sheet = workbook.get_sheet_by_name(sheet_name).to_python()
        for series, year, *values in sheet:
            adjusted, category, measure = ADJUSTMENT[series[0]], series[1:4], series[4:]
            assert len(values) == 12 and measure in WORKBOOK_MEASURES
            for month, value in enumerate(values, 1):
                if value in ("", "NA"):  # NA: semiconductor shipments of 18 months, absent from the ZIP too
                    continue
                key = date(int(year), month, 1), category, measure, adjusted
                assert key not in observations and value == int(value)
                observations[key] = int(value)
    return observations


def published_rows():
    result = postgres.query("""
        SELECT month, category_code, measure_code, seasonally_adjusted, value_million_usd
        FROM m3.observations;
    """)
    rows = {}
    for line in result.splitlines():
        month, category, measure, adjusted, value = line.split("|")
        key = date.fromisoformat(month), category, measure, {"t": True, "f": False}[adjusted]
        assert key not in rows
        rows[key] = int(value)
    return rows


def check_rows(rows, expected):
    """Require the workbooks' keys and values; unfilled orders have no local workbook."""
    assert {key: value for key, value in rows.items() if key[2] != "UO"} == expected
    assert len(expected) == 247_200 and len(rows) == 288_900


def check_indicators():
    """Recompute the percent changes and the inventory ratios from the dollar estimates."""
    assert postgres.query("""
        WITH changes AS (
            SELECT i.value, 100.0 * (now.value_million_usd - before.value_million_usd)
                            / abs(before.value_million_usd) AS computed
            FROM m3.indicators i
            JOIN m3.observations now ON (now.month, now.category_code, now.measure_code, now.seasonally_adjusted)
                = (i.month, i.category_code, substr(i.measure_code, 4), i.seasonally_adjusted)
            JOIN m3.observations before ON (before.month, before.category_code, before.measure_code,
                                            before.seasonally_adjusted)
                = ((i.month - interval '1 month')::date, i.category_code, substr(i.measure_code, 4),
                   i.seasonally_adjusted)
            WHERE i.measure_code LIKE 'MPC%' AND before.value_million_usd <> 0
        ), ratios AS (
            SELECT i.value, ti.value_million_usd::numeric / vs.value_million_usd AS computed
            FROM m3.indicators i
            JOIN m3.observations ti USING (month, category_code, seasonally_adjusted)
            JOIN m3.observations vs USING (month, category_code, seasonally_adjusted)
            WHERE i.measure_code = 'IS' AND ti.measure_code = 'TI' AND vs.measure_code = 'VS'
        )
        SELECT (SELECT count(*) FILTER (WHERE abs(value - computed) > 0.0501) FROM changes),
               (SELECT count(*) > 288000 FROM changes),
               (SELECT count(*) FILTER (WHERE abs(value - computed) > 0.00501) FROM ratios),
               (SELECT count(*) FROM ratios);
    """) == "27|t|0|20016"


def population(rows):
    def gap(month, category, adjusted):
        return rows[month, category, "NO", adjusted] - rows[month, category, "VS", adjusted]

    december = [gap(MONTHS[-1], category, True) for category in CATEGORIES]
    assert min(december) < 0 < max(december) and 0 in december

    directions = set()
    for month, category in product(MONTHS, CATEGORIES):
        raw, adjusted = (gap(month, category, condition) for condition in (False, True))
        if raw * adjusted < 0:
            directions.add(raw > 0)
    assert directions == {False, True}

    simultaneous = Counter()
    for previous, month in zip(MONTHS[11:-1], MONTHS[12:], strict=True):
        for category in CATEGORIES[3:]:
            if (rows[month, category, "TI", True] > rows[previous, category, "TI", True]
                    and rows[month, category, "VS", True] < rows[previous, category, "VS", True]):
                simultaneous[month] += 1
    assert {month.year for month, count in simultaneous.items() if count >= 2} == set(range(2019, 2026))

    runs = []
    for category in CATEGORIES:
        below = [gap(month, category, True) < 0 for month in MONTHS]
        runs.append([sum(group) for qualifies, group in groupby(below) if qualifies])
    assert any(not group for group in runs) and any(len(MONTHS) in group for group in runs)
    assert any(any(1 < length < len(MONTHS) for length in group) for group in runs)


def verify_snapshot(snapshot_id):
    source = snapshots.read_snapshot("m3", snapshot_id, verify=True)
    expected = reference(source)
    population(expected)
    with database(), TemporaryDirectory(prefix="m3-") as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        assert m3.acquire(Namespace(from_directory=source.directory)) == source.id
        lab.start_postgres()
        postgres.query(FIRST_EDITION)  # the smaller table of the first edition must be replaced
        result = m3.prepare(source.id)
        assert result == dict(snapshot_id=source.id, observation_rows=288_900, indicator_rows=315_728,
                              month_count=417, category_count=87, measure_count=16)
        assert m3.validate() == result
        complete = published_rows()
        check_rows(complete, expected)
        check_indicators()
        before = postgres.query(PUBLICATION)
        assert m3.prepare(source.id) == result and postgres.query(PUBLICATION) == before

        target = snapshots.dataset_root("m3") / "snapshots" / source.id
        changed = target / "M3-mf.zip"
        with changed.open("ab") as stream:
            stream.write(b"\n")
        try:
            m3.prepare(source.id)
        except ValueError as exc:
            assert "Arquivo divergente do manifesto" in str(exc)
        else:
            raise AssertionError("A preparação aceitou um ZIP com checksum divergente.")
        try:
            m3.acquire(Namespace(from_directory=target))
        except ValueError as exc:
            assert "Arquivo fora da edição fixada" in str(exc)
        else:
            raise AssertionError("A aquisição aceitou um ZIP fora da edição.")
        assert postgres.query(PUBLICATION) == before and published_rows() == complete
        copyfile(source.directory / changed.name, changed)

        postgres.query("""
            UPDATE m3.dataset SET snapshot_id=repeat('0', 64),
                manifest=jsonb_set(manifest, '{snapshot_id}', to_jsonb(repeat('0', 64)));
            UPDATE m3.observations SET value_million_usd=value_million_usd+1 WHERE month='2025-12-01';
            CREATE FUNCTION m3.reject_test() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'm3 insertion failure'; END $$;
            CREATE TRIGGER reject_test BEFORE INSERT ON m3.observations
            FOR EACH STATEMENT EXECUTE FUNCTION m3.reject_test();
        """)
        previous = postgres.query(PUBLICATION), postgres.published("m3"), published_rows()
        try:
            m3.prepare(source.id)
        except subprocess.CalledProcessError as exc:
            assert "m3 insertion failure" in exc.stderr
        else:
            raise AssertionError("O erro de inserção do M3 não foi reproduzido.")
        assert (postgres.query(PUBLICATION), postgres.published("m3"), published_rows()) == previous

        postgres.query("DROP TRIGGER reject_test ON m3.observations;")
        assert m3.prepare(source.id) == result and published_rows() == complete
        postgres.query("UPDATE m3.observations SET value_million_usd=value_million_usd+1 WHERE month='2025-12-01';")
        try:
            m3.validate()
        except subprocess.CalledProcessError as exc:
            assert "Dados publicados divergem do snapshot" in exc.stderr
        else:
            raise AssertionError("A validação aceitou alterações nos dados publicados.")
    return result


def run():
    result = m3.validate()
    snapshot = snapshots.read_snapshot("m3", result["snapshot_id"], verify=True)
    check_rows(published_rows(), reference(snapshot))
    assert verify_snapshot(snapshot.id) == result
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="Verifica o snapshot em um banco descartável antes de instalá-lo.")
    args = parser.parse_args()
    print(verify_snapshot(args.snapshot) if args.snapshot else run())
    print("PASS: M3 workbook comparison, PostgreSQL reproduction and rollback")
