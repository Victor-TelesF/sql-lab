"""Compare all published OPSD values with an independent CSV reader offline."""

from collections import Counter
import csv
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
import json
from shutil import copyfile, copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zoneinfo import ZoneInfo

from real_data import opsd, snapshots


def reference(source):
    metadata = json.loads((source.directory / "datapackage.json").read_text(encoding="utf-8"))
    assert metadata["version"] == "2020-10-06"
    resource = next(entry for entry in metadata["resources"] if entry["path"] == "time_series_60min_singleindex.csv")
    raw = source.directory / resource["path"]
    assert (raw.stat().st_size, snapshots.sha256(raw)) == (resource["bytes"], resource["hash"])
    fields = {field["name"]: field for field in resource["schema"]["fields"]}
    suffixes = ("load_actual_entsoe_transparency", "solar_generation_actual", "wind_generation_actual", "price_day_ahead")
    measurements = {zone: [f"{zone}_{suffix}" for suffix in suffixes] for zone in ("DE_LU", "DK_1", "DK_2")}
    for columns in measurements.values():
        assert [fields[column]["unit"] for column in columns] == ["MW", "MW", "MW", "EUR"]
    market_zone = ZoneInfo("Europe/Copenhagen")
    expected = Counter()
    instants = []
    with raw.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        assert reader.fieldnames == list(fields)
        for total, row in enumerate(reader, start=1):
            local = datetime.fromisoformat(row["cet_cest_timestamp"])
            if local.year != 2019:
                continue
            utc = datetime.fromisoformat(row["utc_timestamp"])
            assert local == utc
            assert local.utcoffset() == utc.astimezone(market_zone).utcoffset()
            instants.append(utc)
            offset = int(local.utcoffset().total_seconds() // 60)
            for zone, columns in measurements.items():
                values = tuple(Decimal(row[column]) if row[column] else None for column in columns)
                expected[(zone, utc, local.replace(tzinfo=None), offset, *values)] += 1

    assert total == 50_401
    first_hour = datetime(2018, 12, 31, 23, tzinfo=UTC)
    assert instants == [first_hour + timedelta(hours=hour) for hour in range(8760)]
    with opsd.connect() as db:
        assert Counter(db.sql("SELECT * FROM opsd_hourly").fetchall()) == expected


def population():
    with opsd.connect() as db:
        assert db.sql("""
            SELECT zone, local_hour::DATE, count(*), count(DISTINCT local_hour),
                   count(load_mw), list(DISTINCT utc_offset_minutes ORDER BY utc_offset_minutes)
            FROM opsd_hourly
            WHERE local_hour::DATE IN (DATE '2019-03-31', DATE '2019-10-27')
            GROUP BY zone, local_hour::DATE ORDER BY 1, 2
        """).fetchall() == [
            ("DE_LU", date(2019, 3, 31), 23, 23, 20, [60, 120]),
            ("DE_LU", date(2019, 10, 27), 25, 24, 25, [60, 120]),
            ("DK_1", date(2019, 3, 31), 23, 23, 23, [60, 120]),
            ("DK_1", date(2019, 10, 27), 25, 24, 25, [60, 120]),
            ("DK_2", date(2019, 3, 31), 23, 23, 23, [60, 120]),
            ("DK_2", date(2019, 10, 27), 25, 24, 25, [60, 120]),
        ]
        assert db.execute("""
            SELECT count(*) = 36 AND bool_and(available_load > 0 AND available_solar > 0
                       AND available_wind > 0 AND available_price > 0)
            FROM (
                SELECT zone, date_trunc('month', local_hour), count(load_mw) AS available_load,
                       count(solar_mw) AS available_solar, count(wind_mw) AS available_wind,
                       count(price_eur_mwh) AS available_price
                FROM opsd_hourly GROUP BY 1, 2
            ) monthly
        """).fetchone() == (True,)
        assert db.execute("""
            WITH prices AS (
                SELECT utc_hour, price_eur_mwh, count(price_eur_mwh) OVER hourly AS reported,
                       max(price_eur_mwh) OVER hourly AS highest
                FROM opsd_hourly WINDOW hourly AS (PARTITION BY utc_hour)
            ), leaders AS (
                SELECT utc_hour, count(*) FILTER (WHERE price_eur_mwh = highest) AS leading_zones
                FROM prices WHERE reported = 3 GROUP BY utc_hour
            )
            SELECT count(*), bool_or(leading_zones = 1), bool_or(leading_zones > 1)
            FROM leaders
        """).fetchone() == (8758, True, True)
        assert db.execute("""
            SELECT count(DISTINCT later.zone) FROM opsd_hourly AS later
            JOIN opsd_hourly AS earlier ON earlier.zone = later.zone
              AND earlier.utc_hour = later.utc_hour - INTERVAL '1 hour'
            WHERE later.price_eur_mwh < 0 AND earlier.price_eur_mwh < 0
              AND later.solar_mw IS NOT NULL AND later.wind_mw IS NOT NULL
        """).fetchone() == (3,)


def reproduction(source, result):
    with TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        root = snapshots.dataset_root("opsd")
        copytree(source.directory, root / "snapshots" / source.id)
        assert opsd.prepare(source.id) == result
        pointer = root / "current"
        published_at = pointer.stat().st_mtime_ns
        assert opsd.prepare(source.id) == result
        assert pointer.stat().st_mtime_ns == published_at

        def changed_metadata(staging):
            for entry in source.files:
                path = staging / entry["name"]
                copyfile(source.directory / entry["name"], path)
                if path.suffix == ".json":
                    with path.open("ab") as stream:
                        stream.write(b"\n")
                    entry = dict(entry, sha256=snapshots.sha256(path), bytes=path.stat().st_size)
                yield entry

        candidate = snapshots.acquire("opsd", source.parameters, changed_metadata)
        try:
            opsd.prepare(candidate)
        except ValueError as exc:
            assert "diverge da versão" in str(exc)
        else:
            raise AssertionError("O OPSD aceitou metadados diferentes da versão validada.")
        assert not (root / "prepared" / candidate).exists()
        assert pointer.stat().st_mtime_ns == published_at and opsd.validate() == result

        path = root / "prepared" / source.id / "hourly.parquet"
        replacement = path.with_name("changed.parquet")
        with opsd.connect() as db:
            db.sql("""
                SELECT * REPLACE ((price_eur_mwh + 1)::DECIMAL(18,4) AS price_eur_mwh)
                FROM opsd_hourly
            """).write_parquet(str(replacement))
        replacement.replace(path)
        try:
            opsd.validate()
        except ValueError as exc:
            assert "divergem do CSV" in str(exc)
        else:
            raise AssertionError("O OPSD aceitou um Parquet com preços alterados.")


def run():
    result = opsd.validate()
    source = snapshots.current_snapshot("opsd", verify=True)
    reference(source)
    population()
    reproduction(source, result)
    return result


if __name__ == "__main__":
    print(run())
    print("PASS: OPSD source coverage, offline reproduction and rejection of divergent data")
