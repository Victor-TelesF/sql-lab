"""Compare the published FAF flows with the archived regional CSV offline."""

from collections import Counter
import csv
from decimal import Decimal
from io import TextIOWrapper
from shutil import copyfile, copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from real_data import faf, snapshots


def reference(source):
    expected = Counter()
    with ZipFile(source.directory / "FAF6.0.zip") as archive, TextIOWrapper(
        archive.open("FAF6.0.csv"), encoding="utf-8-sig", newline="",
    ) as stream:
        for total, row in enumerate(csv.DictReader(stream, strict=True), start=1):
            if "261" not in (row["dms_orig"], row["dms_dest"]):
                continue
            expected[(
                row["fr_orig"] or None,
                row["dms_orig"],
                row["dms_dest"],
                row["fr_dest"] or None,
                int(row["fr_inmode"]) if row["fr_inmode"] else None,
                int(row["dms_mode"]),
                int(row["fr_outmode"]) if row["fr_outmode"] else None,
                row["sctg2"],
                int(row["trade_type"]),
                Decimal(row["tons_2022"]),
                Decimal(row["value_2022"]),
            )] += 1
    assert total == 1_921_887
    with faf.connect() as db:
        assert Counter(db.sql("SELECT * FROM faf_flows").fetchall()) == expected


def population():
    with faf.connect() as db:
        assert db.sql("""
            SELECT trade_type, count(*), count(DISTINCT dms_mode),
                   count(DISTINCT (dms_orig, dms_dest)),
                   sum(tons_2022), sum(value_2022)
            FROM faf_flows GROUP BY trade_type ORDER BY trade_type
        """).fetchall() == [
            (1, 12678, 7, 267, Decimal("210704.367276"), Decimal("483640.662039")),
            (2, 26074, 7, 233, Decimal("70621.521086"), Decimal("200904.702584")),
            (3, 24042, 7, 220, Decimal("66819.966085"), Decimal("180582.097977")),
        ]
        assert db.sql("""
            SELECT count(DISTINCT dms_orig), count(DISTINCT dms_dest),
                   count(DISTINCT sctg2), count(DISTINCT fr_orig), count(DISTINCT fr_dest),
                   count(*) FILTER (WHERE value_2022 = 0),
                   bool_and(tons_2022 > 0 AND value_2022 >= 0),
                   bool_and(
                       (fr_orig IS NOT NULL AND fr_inmode IS NOT NULL) = (trade_type = 2)
                       AND (fr_orig IS NULL AND fr_inmode IS NULL) = (trade_type <> 2)
                       AND (fr_dest IS NOT NULL AND fr_outmode IS NOT NULL) = (trade_type = 3)
                       AND (fr_dest IS NULL AND fr_outmode IS NULL) = (trade_type <> 3)
                   )
            FROM faf_flows
        """).fetchall() == [(134, 134, 42, 8, 8, 9, True, True)]
        assert db.sql("""
            SELECT dms_orig = '261' AS from_detroit, dms_dest = '261' AS to_detroit,
                   count(DISTINCT (dms_orig, dms_dest)), count(DISTINCT sctg2)
            FROM faf_flows WHERE trade_type = 1 GROUP BY 1, 2 ORDER BY 1, 2
        """).fetchall() == [(False, True, 133, 42), (True, False, 133, 39), (True, True, 1, 40)]
        assert db.sql("""
            WITH international AS (
                SELECT trade_type, dms_mode, coalesce(fr_inmode, fr_outmode) AS foreign_mode
                FROM faf_flows WHERE trade_type IN (2, 3)
            )
            SELECT count(*) FROM (
                SELECT trade_type FROM international GROUP BY trade_type
                HAVING count(DISTINCT (dms_mode, foreign_mode)) > 1
                   AND bool_or(dms_mode = foreign_mode) AND bool_or(dms_mode <> foreign_mode)
            )
        """).fetchall() == [(2,)]


def reproduction(source, result):
    with TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        root = snapshots.dataset_root("faf")
        copytree(source.directory, root / "snapshots" / source.id)
        assert faf.prepare(source.id) == result
        pointer = root / "current"
        published_at = pointer.stat().st_mtime_ns
        assert faf.prepare(source.id) == result
        assert pointer.stat().st_mtime_ns == published_at

        def changed_archive(staging):
            for entry in source.files:
                path = staging / entry["name"]
                copyfile(source.directory / entry["name"], path)
                if path.suffix == ".zip":
                    with path.open("ab") as archive:
                        archive.write(b"\x00")
                    entry = dict(entry, sha256=snapshots.sha256(path), bytes=path.stat().st_size)
                yield entry

        candidate = snapshots.acquire("faf", source.parameters, changed_archive)
        try:
            faf.prepare(candidate)
        except ValueError as exc:
            assert "diverge do piloto" in str(exc)
        else:
            raise AssertionError("O FAF aceitou um ZIP diferente da versão validada.")
        assert pointer.stat().st_mtime_ns == published_at and faf.validate() == result

        path = root / "prepared" / source.id / "flows.parquet"
        changed = path.with_name("changed.parquet")
        with faf.connect() as db:
            db.sql("""
                SELECT * REPLACE ((value_2022 + 1)::DECIMAL(18,6) AS value_2022)
                FROM faf_flows
            """).write_parquet(str(changed))
        changed.replace(path)
        try:
            faf.validate()
        except ValueError as exc:
            assert "divergem do CSV" in str(exc)
        else:
            raise AssertionError("O FAF aceitou um Parquet com valores alterados.")


def run():
    result = faf.validate()
    source = snapshots.current_snapshot("faf", verify=True)
    reference(source)
    population()
    reproduction(source, result)
    return result


if __name__ == "__main__":
    print(run())
    print("PASS: FAF source coverage, offline reproduction and rejection of divergent data")
