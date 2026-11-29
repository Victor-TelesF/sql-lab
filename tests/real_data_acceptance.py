"""Exercise the installed real datasets and failure paths without external access."""

from argparse import Namespace
import csv
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
import gzip
import json
from pathlib import Path
import re
from shutil import copyfile, copyfileobj, copytree
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from integration import ROOT, database, lab
import bea_acceptance
import bls_cpi_acceptance
import nhtsa_acceptance
import cms_acceptance
import exoplanets_acceptance
import faf_acceptance
import icoads_acceptance
import m3_acceptance
import mrts_acceptance
import opsd_acceptance
import world_bank_acceptance
from real_data import argo, bts, comcat, eia930, gaia, ghcn, postgres, ris, sdss, sec, snapshots, tlc


def catalog():
    root = ROOT / "challenges" / "real"
    rows = re.findall(r"^\| ([A-Z]+\d+) .*\]\(([^)]+)\) \|$", (root / "README.md").read_text(), re.M)
    assert len(rows) == len({challenge for challenge, _ in rows}) == 84
    assert {path for _, path in rows} == {p.relative_to(root).as_posix() for p in root.glob("*/*.md")}
    for challenge, path in rows:
        assert (root / path).read_text().startswith(f"# {challenge} ")


def comcat_population():
    assert postgres.query("""
        SELECT count(DISTINCT date_trunc('quarter', origin_at)) = 20
           AND count(DISTINCT width_bucket(magnitude, ARRAY[5.0, 6.0])) = 3
           AND count(DISTINCT latitude < 0) FILTER (WHERE depth_km > 300) = 2
           AND count(DISTINCT date_trunc('month', origin_at)) FILTER (WHERE magnitude >= 5) = 60
           AND min(updated_at - origin_at) < max(updated_at - origin_at)
        FROM comcat.events;
    """) == "t"


def tlc_population():
    with tlc.connect() as db:
        assert db.execute("""
            SELECT count(DISTINCT t.source_month)=12
               AND count(DISTINCT extract(isodow FROM t.tpep_pickup_datetime))=7
               AND count(DISTINCT p.Borough) FILTER (WHERE p.LocationID < 264)>1
               AND count(DISTINCT t.payment_type) FILTER (WHERE source_month='2024-10')>1
               AND count(*) FILTER (WHERE t.total_amount<0 AND source_month='2024-10')>0
               AND count(*) FILTER (WHERE t.tpep_dropoff_datetime>t.tpep_pickup_datetime)>0
            FROM yellow_trips t LEFT JOIN taxi_zones p ON t.PULocationID=p.LocationID;
        """).fetchone() == (True,)
        assert db.execute("""
            SELECT EXISTS (
                SELECT 1 FROM yellow_trips
                WHERE PULocationID < 264 AND DOLocationID < 264
                  AND tpep_dropoff_datetime>tpep_pickup_datetime
                  AND tpep_pickup_datetime >= TIMESTAMP '2024-01-01'
                  AND tpep_pickup_datetime < TIMESTAMP '2025-01-01'
                GROUP BY PULocationID, DOLocationID
                HAVING count(DISTINCT extract(isodow FROM tpep_pickup_datetime))=7
                   AND count(DISTINCT extract(hour FROM tpep_pickup_datetime))=24
            );
        """).fetchone() == (True,)


def argo_population():
    import numpy as np
    from netCDF4 import Dataset

    observed = postgres.query("""
        SELECT count(DISTINCT date_trunc('month', observed_at))=12
           AND count(DISTINCT wmo)>1
           AND count(DISTINCT data_mode)>1
           AND count(*) FILTER (WHERE temperature_levels>10 AND salinity_levels>10)>0
           AND count(*) FILTER (WHERE adjusted_pressure_levels>10)>0
           AND count(DISTINCT date_trunc('quarter', observed_at))
               FILTER (WHERE adjusted_pressure_levels>10)=4
        FROM argo.profiles JOIN argo.profile_files USING (netcdf_file);
    """)
    assert observed == "t"
    assert postgres.query("SELECT count(*) FROM argo.profile_files;") == "301"
    current = postgres.published("argo")["snapshot_id"]
    samples = postgres.query("""
        SELECT DISTINCT ON (wmo) netcdf_file, profile_index
        FROM argo.profiles JOIN argo.profile_files USING (netcdf_file)
        WHERE salinity_levels > 10 AND adjusted_pressure_levels > 10
        ORDER BY wmo, cycle, profile_index LIMIT 12;
    """)
    matched = 0
    for row in samples.splitlines():
        path, index = row.split("|")
        with Dataset(argo.profile_file(current, path)) as data:
            assert {"PRES_QC", "TEMP_ADJUSTED", "PSAL_ADJUSTED"} <= data.variables.keys()
            raw, adjusted = (np.ma.getmaskarray(data[name][int(index)]) for name in ("PSAL", "PSAL_ADJUSTED"))
            matched += int(np.count_nonzero(~raw & ~adjusted) > 10)
    assert matched >= 2


def eia930_population():
    assert postgres.query("""
        WITH days AS (
            SELECT ba_code, operating_date, count(*) AS hours, count(DISTINCT local_hour_end) AS civil
            FROM eia930.balance
            WHERE ba_code IN ('CISO', 'MISO') AND operating_date IN ('2024-03-10', '2024-11-03')
            GROUP BY ba_code, operating_date
        ), series AS (
            SELECT ba_code, count(*) AS hours, max(utc_hour_end) - min(utc_hour_end) AS span
            FROM eia930.balance GROUP BY ba_code
        )
        SELECT (SELECT count(*) FROM days WHERE
                    (ba_code, operating_date, hours, civil) IN (
                        ('CISO', DATE '2024-03-10', 23, 23), ('CISO', DATE '2024-11-03', 25, 24),
                        ('MISO', DATE '2024-03-10', 24, 24), ('MISO', DATE '2024-11-03', 24, 24)
                    )) = 4
           AND (SELECT count(*) = 61 AND bool_and(hours = 8784 AND span = INTERVAL '8783 hours') FROM series)
           AND (SELECT count(*) FROM (
                    SELECT ba_code FROM eia930.balance
                    WHERE ba_code IN ('CISO', 'PJM') AND demand_mw IS NOT NULL
                      AND demand_forecast_mw IS NOT NULL
                    GROUP BY ba_code HAVING count(DISTINCT date_trunc('month', operating_date)) = 12
                ) AS covered) = 2
           AND EXISTS (
                SELECT FROM eia930.balance b JOIN eia930.generation g USING (ba_code, utc_hour_end)
                GROUP BY ba_code
                HAVING count(reported_mw) FILTER (WHERE fuel_code='solar' AND extract(month FROM operating_date)=6) > 0
                   AND count(reported_mw) FILTER (WHERE fuel_code='solar_with_storage' AND extract(month FROM operating_date)=7) > 0
                   AND count(reported_mw) FILTER (WHERE fuel_code='solar_without_storage' AND extract(month FROM operating_date)=7) > 0
           )
           AND EXISTS (
                SELECT FROM eia930.interchange i
                JOIN eia930.interchange j ON (i.ba_code, i.neighbor_ba_code, i.utc_hour_end) =
                                            (j.neighbor_ba_code, j.ba_code, j.utc_hour_end)
                WHERE i.ba_code < i.neighbor_ba_code AND i.interchange_mw <> -j.interchange_mw
           )
           AND (SELECT count(*) FROM eia930.authorities) = 69
           AND NOT EXISTS (
                SELECT FROM eia930.balance b LEFT JOIN eia930.generation g USING (ba_code, utc_hour_end)
                GROUP BY b.ba_code, b.utc_hour_end, b.operating_date
                HAVING count(g.fuel_code) <> CASE WHEN b.operating_date < DATE '2024-07-01' THEN 9 ELSE 16 END
                    OR bool_or((b.operating_date < DATE '2024-07-01') <> (g.fuel_code IN
                        ('solar', 'wind', 'hydro_and_pumped_storage'))
                        AND g.fuel_code NOT IN ('coal','natural_gas','nuclear','petroleum','other_fuel','unknown_fuel'))
           )
           AND EXISTS (SELECT FROM eia930.generation WHERE reported_mw=0)
           AND EXISTS (SELECT FROM eia930.generation WHERE reported_mw IS NULL
                         AND imputed_mw IS NULL AND adjusted_mw IS NULL);
    """) == "t"


def eia930_source_totals(snapshot_id):
    import duckdb

    snapshot = snapshots.read_snapshot("eia930", snapshot_id, verify=True)
    with duckdb.connect() as source:
        for file in snapshot.files:
            table = file["product"]
            source_value, sql_value = ("Demand (MW)", "demand_mw") if table == "balance" else (
                "Interchange (MW)", "interchange_mw")
            expected = source.execute(f"""
                SELECT count(*), count(DISTINCT "Data Date"), count(DISTINCT "Balancing Authority"),
                    count(*) - count("{source_value}"), sum("{source_value}"::bigint),
                    min(strptime("UTC Time at End of Hour", '%m/%d/%Y %I:%M:%S %p'))::varchar,
                    max(strptime("UTC Time at End of Hour", '%m/%d/%Y %I:%M:%S %p'))::varchar
                FROM read_csv(?, header=true, delim=',', all_varchar=true);
            """, [str(snapshot.directory / file["name"])]).fetchone()
            relation = "eia930.balance"
            if table == "interchange":
                relation = "eia930.interchange JOIN eia930.balance USING (ba_code, utc_hour_end)"
            actual = postgres.query(f"""
                SELECT json_build_array(count(*), count(DISTINCT operating_date), count(DISTINCT ba_code),
                    count(*) - count({sql_value}), sum({sql_value}::bigint),
                    min(utc_hour_end AT TIME ZONE 'UTC')::text, max(utc_hour_end AT TIME ZONE 'UTC')::text)
                FROM {relation}
                WHERE (extract(month FROM operating_date) <= 6) IS {file['semester'] == 1};
            """)
            assert tuple(json.loads(actual)) == expected, file["name"]


def sdss_population(result):
    from astropy.io import fits
    from astropy.table import Table
    import numpy as np

    snapshot = snapshots.current_snapshot("sdss")
    expected = Counter()
    for catalog in snapshot.directory.glob("spZbest-*.fits"):
        table = Table.read(catalog, hdu=1)
        expected.update(zip(table["MJD"], table["OBJTYPE"], table["CLASS"], table["ZWARNING"] != 0))
    with sdss.connect() as db:
        observed = db.execute("""
            SELECT mjd, objtype, class, zwarning <> 0, count(*) FROM sdss_catalog GROUP BY ALL
        """).fetchall()
        assert {(mjd, objtype, label, warning): n for mjd, objtype, label, warning, n in observed} == expected
        assert db.execute("""
            WITH pairs AS (
                SELECT a.class, (a.zwarning = 0) != (b.zwarning = 0) AS changes_warning,
                       a.zwarning = 0 AND b.zwarning = 0 AS no_warnings,
                       a.class != b.class AS changes_class, a.z != b.z AS changes_redshift,
                       a.sn_median_all != b.sn_median_all AS changes_snr,
                       a.spectrum_file IS NOT NULL AND b.spectrum_file IS NOT NULL AS local_pair
                FROM sdss_catalog a JOIN sdss_catalog b USING (field, catalog_id, sdss_id)
                WHERE a.mjd < b.mjd AND a.objtype = 'QSO' AND b.objtype = 'QSO'
            )
            SELECT count(*) FILTER (WHERE local_pair) = 16
               AND count(DISTINCT class) FILTER (WHERE local_pair AND no_warnings) = 3
               AND count(*) FILTER (WHERE local_pair AND changes_warning) = 4
               AND count(*) FILTER (WHERE no_warnings AND changes_class) > 0
               AND count(*) FILTER (WHERE changes_redshift AND changes_snr) > 0
            FROM pairs
        """).fetchone() == (True,)
        files = db.execute("""
            SELECT mjd, catalog_id, sdss_id, class, z, zwarning, spectrum_file
            FROM sdss_catalog WHERE spectrum_file IS NOT NULL ORDER BY catalog_id, mjd
        """).fetchall()

    grids = {}
    labels = {}
    total_pixels = 0
    for mjd, catalog_id, sdss_id, label, z, warning, filename in files:
        with fits.open(sdss.spectrum_file(filename)) as file:
            summary = file["SPALL"].data[0]
            assert tuple(summary[name] for name in ("MJD", "CATALOGID", "SDSS_ID", "CLASS", "Z", "ZWARNING")) == (
                mjd, catalog_id, sdss_id, label, z, warning)
            pixels = file["COADD"].data
            flux, model = pixels["FLUX"], pixels["MODEL"]
            valid = (pixels["IVAR"] > 0) & np.isfinite(flux) & np.isfinite(model)
            clean = valid & (pixels["OR_MASK"] == 0)
            assert clean.any() and (valid & ~clean).any()
            assert np.any(flux[clean] != model[clean])
            total_pixels += len(pixels)
            grids.setdefault(catalog_id, []).append(pixels["LOGLAM"][clean])
            labels.setdefault(catalog_id, []).append((label, warning))
    assert len(files) == result["spectra"] and total_pixels == result["pixels"]
    classes_with_two_bands = set()
    warning_pairs_with_two_bands = 0
    for catalog_id, (first, second) in grids.items():
        shared = np.power(10, np.intersect1d(first, second))
        assert shared.size > 0
        if np.count_nonzero(shared < 6000) > 100 and np.count_nonzero(shared > 6000) > 100:
            (first_label, first_warning), (second_label, second_warning) = labels[catalog_id]
            if first_label == second_label and first_warning == second_warning == 0:
                classes_with_two_bands.add(first_label)
            warning_pairs_with_two_bands += (first_warning == 0) != (second_warning == 0)
    assert classes_with_two_bands == {"STAR", "GALAXY", "QSO"}
    assert warning_pairs_with_two_bands >= 3


def sdss_reproduction(result):
    source = snapshots.current_snapshot("sdss")
    with TemporaryDirectory() as temporary, patch.dict("os.environ", SQL_LAB_DATA_ROOT=temporary):
        directory = snapshots.dataset_root("sdss") / "snapshots" / source.id
        copytree(source.directory, directory)
        assert sdss.prepare(source.id) == result and sdss.validate() == result
        pointer = snapshots.dataset_root("sdss") / "current"
        published_at = pointer.stat().st_mtime_ns
        assert sdss.prepare(source.id) == result and pointer.stat().st_mtime_ns == published_at

        def collect(stage):
            for file in source.files:
                path = stage / file["name"]
                path.parent.mkdir(parents=True, exist_ok=True)
                if file["name"] == sdss.CATALOG_INDEX:
                    path.write_text("0" * 40 + "  spZbest-015166-59250.fits\n", encoding="ascii")
                    yield dict(file, sha256=snapshots.sha256(path), bytes=path.stat().st_size)
                else:
                    path.hardlink_to(directory / file["name"])
                    yield file

        rejected = snapshots.acquire("sdss", source.parameters, collect)
        try:
            sdss.prepare(rejected)
        except ValueError as exc:
            assert "SHA-1 publicado" in str(exc)
        else:
            raise AssertionError("SDSS published a catalog that disagrees with the source checksum.")
        assert sdss.validate() == result and pointer.stat().st_mtime_ns == published_at


def gaia_population(result):
    from astropy.io.votable import parse_single_table

    snapshot = snapshots.current_snapshot("gaia")
    official_count = parse_single_table(snapshot.directory / gaia.COUNT).array["source_count"][0]
    raw_tables = [parse_single_table(snapshot.directory / name).array for name in gaia.CATALOG_QUERIES]
    raw_coverage = Counter(
        (int(row["astrometric_params_solved"]), bool(row["duplicated_source"]))
        for table in raw_tables for row in table
    )
    with gaia.connect() as db:
        assert db.execute("SELECT count(*), count(DISTINCT source_id) FROM gaia_sources").fetchone() == (
            official_count, official_count,
        )
        assert official_count == result["sources"] == sum(map(len, raw_tables))
        rows = db.execute("SELECT source_id, parallax FROM gaia_sources ORDER BY source_id").fetchall()
        assert rows == sorted(
            pair for table in raw_tables for pair in zip(table["source_id"].tolist(), table["parallax"].tolist())
        )
        actual_coverage = db.execute("""
            SELECT astrometric_params_solved, duplicated_source, count(*) FROM gaia_sources GROUP BY ALL
        """).fetchall()
        assert {(solution, duplicate): count for solution, duplicate, count in actual_coverage} == raw_coverage
        bands = db.execute("""
            SELECT CASE WHEN phot_g_mean_mag < 17 THEN 1 WHEN phot_g_mean_mag < 19 THEN 2 ELSE 3 END AS band,
                   count(*) FILTER (WHERE parallax IS NULL),
                   count(*) FILTER (WHERE parallax > 0),
                   count(*) FILTER (WHERE parallax <= 0 AND parallax_error > 0)
            FROM gaia_sources WHERE phot_g_mean_mag IS NOT NULL GROUP BY band ORDER BY band
        """).fetchall()
        assert [band for band, *_ in bands] == [1, 2, 3]
        assert all(positive and nonpositive for _, _, positive, nonpositive in bands)
        assert sum(missing for _, missing, *_ in bands) > 0
        quality = db.execute("""
            SELECT astrometric_params_solved, count(*) FILTER (WHERE ruwe < 1.4),
                   count(*) FILTER (WHERE ruwe >= 1.4)
            FROM gaia_sources WHERE astrometric_params_solved IN (31, 95)
            GROUP BY astrometric_params_solved ORDER BY astrometric_params_solved
        """).fetchall()
        assert [solution for solution, *_ in quality] == [31, 95]
        assert all(kept and discarded for _, kept, discarded in quality)
        regions = db.execute("""
            SELECT cos(radians(dec)) * cos(radians(24.1167)) * cos(radians(ra - 56.75))
                       + sin(radians(dec)) * sin(radians(24.1167)) >= cos(radians(0.25)) AS center,
                   count(*) FILTER (WHERE ruwe < 1.4 AND pmra_error > 0 AND pmdec_error > 0)
            FROM gaia_sources WHERE pmra IS NOT NULL AND pmdec IS NOT NULL GROUP BY center
        """).fetchall()
        assert {center for center, count in regions if count > 0} == {False, True}


def gaia_reproduction(result):
    source = snapshots.current_snapshot("gaia")
    with TemporaryDirectory(prefix="gaia-acceptance-") as temporary, patch.dict(
        "os.environ", SQL_LAB_DATA_ROOT=temporary,
    ):
        directory = snapshots.dataset_root("gaia") / "snapshots" / source.id
        copytree(source.directory, directory)
        assert gaia.prepare(source.id) == result and gaia.validate() == result
        pointer = snapshots.dataset_root("gaia") / "current"
        published_at = pointer.stat().st_mtime_ns
        assert gaia.prepare(source.id) == result and pointer.stat().st_mtime_ns == published_at

        def incorrect_count(staging):
            for file in source.files:
                path = staging / file["name"]
                copyfile(source.directory / file["name"], path)
                if file["name"] == gaia.COUNT:
                    content = path.read_text(encoding="utf-8")
                    before = f"<TD>{result['sources']}</TD>"
                    assert content.count(before) == 1
                    path.write_text(content.replace(before, f"<TD>{result['sources'] + 1}</TD>"), encoding="utf-8")
                yield dict(file, bytes=path.stat().st_size, sha256=snapshots.sha256(path))

        rejected = snapshots.acquire("gaia", source.parameters, incorrect_count)
        try:
            gaia.prepare(rejected)
        except ValueError as exc:
            assert "Contagem Gaia divergente" in str(exc)
        else:
            raise AssertionError("Gaia aceitou contagem divergente.")
        assert gaia.validate() == result and pointer.stat().st_mtime_ns == published_at

        with (directory / "sources-south.vot").open("ab") as file:
            file.write(b"\n")
        try:
            gaia.validate()
        except ValueError as exc:
            assert "Arquivo divergente do manifesto" in str(exc)
        else:
            raise AssertionError("Gaia aceitou um VOTable alterado.")


def eia930_failure(snapshot_id):
    snapshot = snapshots.read_snapshot("eia930", snapshot_id, verify=True)
    files = [file for file in snapshot.files if file["semester"] == 1]
    first_day, next_semester = date(2024, 1, 1), date(2024, 7, 1)

    def collect(directory, value):
        for file in files:
            filename = file["name"]
            with (snapshot.directory / filename).open(newline="", encoding="utf-8-sig") as stream:
                reader = csv.DictReader(stream)
                record = next(reader)
                fields = reader.fieldnames
            record["Demand (MW)" if file["product"] == "balance" else "Interchange (MW)"] = str(value)
            path = directory / filename
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fields)
                writer.writeheader()
                for day_offset in range((next_semester - first_day).days):
                    day = (first_day + timedelta(days=day_offset)).strftime("%m/%d/%Y")
                    record.update({
                        "Data Date": day,
                        "Local Time at End of Hour": f"{day} 1:00:00 AM",
                        "UTC Time at End of Hour": f"{day} 7:00:00 AM",
                    })
                    writer.writerow(record)
            yield dict(file, bytes=path.stat().st_size, sha256=snapshots.sha256(path))

    with database(), TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        parameters = dict(year=2024, semesters=[1])
        initial = snapshots.acquire("eia930", parameters, lambda root: collect(root, 420))
        replacement = snapshots.acquire("eia930", parameters, lambda root: collect(root, 421))
        published = eia930.prepare(initial)
        published_at = postgres.query("SELECT published_at FROM eia930.dataset;")
        postgres.query("""
            CREATE FUNCTION eia930.reject_insert() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'Rejeição de teste após inserir balanço'; END $$;
            CREATE TRIGGER reject_insert BEFORE INSERT ON eia930.interchange
            FOR EACH STATEMENT EXECUTE FUNCTION eia930.reject_insert();
        """)
        try:
            eia930.prepare(replacement)
        except subprocess.CalledProcessError as exc:
            assert "Rejeição de teste após inserir balanço" in exc.stderr
        else:
            raise AssertionError("EIA-930 published an incomplete replacement.")
        assert eia930.validate() == published
        assert postgres.query("SELECT published_at FROM eia930.dataset;") == published_at


def postgres_failure():
    structure = """
        CREATE TABLE IF NOT EXISTS publication_test.rows (id integer PRIMARY KEY, value text NOT NULL);
    """
    columns = ("id", "value")
    initial = snapshots.Snapshot(Path("."), {"snapshot_id": "initial"})
    broken = snapshots.Snapshot(Path("."), {"snapshot_id": "broken"})
    with database():
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        postgres.publish("publication_test", "rows", structure, columns, [(1, "original")], initial, {})
        try:
            postgres.publish("publication_test", "rows", structure, columns, [(2, "new"), (2, "duplicate")], broken, {})
        except subprocess.CalledProcessError:
            pass
        else:
            raise AssertionError("PostgreSQL published a release with a duplicate key.")
        assert postgres.published("publication_test")["snapshot_id"] == "initial"
        assert postgres.query("SELECT id, value FROM publication_test.rows;") == "1|original"


def tlc_failure():
    parameters = dict(year=2024, months=[1], vehicle="yellow")
    trip_file = "yellow_tripdata_2024-01.parquet"

    def collect(directory, duplicate):
        with tlc._database() as db:
            db.sql("""
                SELECT value tpep_pickup_datetime, value tpep_dropoff_datetime,
                       1 PULocationID, 1 DOLocationID, 1.0 trip_distance, 1.0 fare_amount,
                       1.0 total_amount, 1 payment_type, 0.0 tip_amount, 1 passenger_count
                FROM generate_series(DATE '2024-01-01', DATE '2024-01-31', INTERVAL '1 day') AS days(value)
            """).write_parquet(str(directory / trip_file))
        zones = "LocationID,Borough,Zone,service_zone\n1,Example,Example,Example\n"
        if duplicate:
            zones += "1,Example,Duplicate,Example\n"
        (directory / tlc.ZONES).write_text(zones)
        for name, metadata in [(trip_file, {"month": 1}), (tlc.ZONES, {})]:
            path = directory / name
            yield dict(name=name, url=f"file:///{name}", sha256=snapshots.sha256(path),
                       bytes=path.stat().st_size, **metadata)

    with TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        initial = snapshots.acquire("tlc", parameters, lambda root: collect(root, False))
        broken = snapshots.acquire("tlc", parameters, lambda root: collect(root, True))
        assert tlc.prepare(initial)["trips"] == 31
        try:
            tlc.prepare(broken)
        except ValueError as exc:
            assert "duplicados" in str(exc)
        else:
            raise AssertionError("DuckDB published a release with duplicate zones.")
        assert snapshots.current_snapshot("tlc").id == initial
        assert tlc.validate()["trips"] == 31


def unchanged_postgres(module):
    before = postgres.query(f"SELECT snapshot_id, published_at FROM {module.SOURCE}.dataset;")
    result = module.validate()
    assert module.prepare(result["snapshot_id"]) == result
    assert postgres.query(f"SELECT snapshot_id, published_at FROM {module.SOURCE}.dataset;") == before
    return result


def sec_population(result):
    """Reconcile individual disclosures independently with the two source products."""
    source = snapshots.read_snapshot("sec", result["snapshot_id"])
    ends = {"0000320193": {"2022-09-24", "2023-09-30", "2024-09-28"},
            "0000040545": {"2022-12-31", "2023-12-31", "2024-12-31"}}
    expected = []
    for cik, year_ends in ends.items():
        filename = f"CIK{cik}.json"
        filings = json.loads((source.directory / "submissions" / filename).read_bytes())
        recent = filings["filings"]["recent"]
        by_accession = {v: i for i, v in enumerate(recent["accessionNumber"])}
        raw = json.loads((source.directory / "companyfacts" / filename).read_bytes(), parse_float=Decimal)
        for tag in ("Assets", "NetIncomeLoss", "EarningsPerShareDiluted"):
            for unit, facts in raw["facts"]["us-gaap"][tag]["units"].items():
                for fact in facts:
                    if fact["end"] not in year_ends or fact["filed"] > "2025-12-31" or fact["form"] not in ("10-K", "10-K/A"):
                        continue
                    start = fact.get("start")
                    if start and (date.fromisoformat(fact["end"]) - date.fromisoformat(start)).days < 350:
                        continue
                    i = by_accession[fact["accn"]]
                    assert (recent["form"][i], recent["filingDate"][i]) == (fact["form"], fact["filed"])
                    expected.append((cik, filings["name"], tag, unit, start, fact["end"], fact["val"], fact["accn"],
                                     fact["form"], fact["filed"], recent["reportDate"][i], recent["primaryDocument"][i]))
    rows = postgres.query("""SELECT json_build_array(cik,entity_name,concept,unit,period_start,period_end,value,
                                   accession,form,filed,report_date,primary_document)
        FROM sec.facts JOIN sec.filings USING (cik,accession)
        JOIN sec.companies USING (cik) JOIN sec.concepts USING (concept);""")
    assert Counter(tuple(json.loads(row, parse_float=Decimal)) for row in rows.splitlines()) == Counter(expected)
    assert result["series"] == 18 and len(expected) == result["facts"] == 39
    assert postgres.query("SELECT count(*) FROM sec.filings;") == "7"
    assert postgres.query("""
        WITH versions AS (
            SELECT *, lag(value) OVER (PARTITION BY cik, concept, unit, period_start, period_end
                                       ORDER BY filed, accession) AS previous
            FROM sec.facts JOIN sec.filings USING (cik,accession) JOIN sec.concepts USING (concept)
        )
        SELECT count(DISTINCT (cik, period_end)) FILTER (WHERE period_end=report_date) = 6
           AND count(*) FILTER (WHERE value=previous) = 15 AND count(*) FILTER (WHERE value<>previous) = 6
           AND count(DISTINCT (cik, period_end)) FILTER (WHERE concept='NetIncomeLoss' AND filed <= '2024-12-31') = 5
           AND count(*) FILTER (WHERE cik='0000040545' AND concept='NetIncomeLoss' AND period_end='2022-12-31') = 3
        FROM versions;
    """) == "t"


def sec_reproduction(result):
    source = snapshots.read_snapshot("sec", result["snapshot_id"], verify=True)
    with database(), TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        assert sec.acquire(Namespace(inbox=source.directory)) == source.id
        assert sec.prepare(source.id) == result
        assert unchanged_postgres(sec) == result
        sec_population(result)
        published_at = postgres.query("SELECT published_at FROM sec.dataset;")
        for statement in (
            "UPDATE sec.facts SET period_end='2025-12-31' WHERE concept='Assets'",
            "UPDATE sec.filings SET report_date='2021-12-31'",
        ):
            try:
                postgres.query(statement)
            except subprocess.CalledProcessError as exc:
                assert "Exercício do fato posterior" in exc.stderr
            else:
                raise AssertionError("A SEC aceitou fato posterior ao relatório.")
        inbox = Path(directory) / "inbox"
        copytree(source.directory, inbox)
        path = inbox / "companyfacts" / "CIK0000040545.json"
        data = json.loads(path.read_bytes())
        facts = data["facts"]["us-gaap"]["Assets"]["units"]["USD"]
        facts.append(next(f for f in facts if f["form"] == "10-K" and f["end"] == "2022-12-31"
                          and f["filed"] < "2025-01-01"))
        path.write_text(json.dumps(data))
        duplicate = sec.acquire(Namespace(inbox=inbox))
        try:
            sec.prepare(duplicate)
        except subprocess.CalledProcessError as exc:
            assert "duplicate key" in exc.stderr
        else:
            raise AssertionError("SEC publicou duas observações para a mesma chave.")
        assert sec.validate() == result
        assert published_at == postgres.query("SELECT published_at FROM sec.dataset;")


def ris_population():
    with ris.connect() as db:
        assert db.execute("""
            SELECT min(observed_at) = TIMESTAMP '2024-01-01 00:05:00',
                   max(observed_at) = TIMESTAMP '2024-01-01 00:09:59',
                   count(DISTINCT date_trunc('minute', observed_at)) = 5,
                   count(DISTINCT (peer_ip,peer_asn)) = 57, count(DISTINCT prefix) = 16761
            FROM ris_updates
        """).fetchone() == (True,) * 5
        assert db.execute("""
            SELECT contains(prefix, ':') AS ipv6, event_type, count(*), count(DISTINCT prefix)
            FROM ris_updates GROUP BY ALL ORDER BY 1,2
        """).fetchall() == [(False, "A", 103459, 12438), (False, "W", 29385, 8163),
                            (True, "A", 89869, 4249), (True, "W", 9374, 794)]
        assert db.execute("""
            SELECT count(*) FROM (SELECT prefix FROM ris_updates WHERE event_type='A' GROUP BY prefix
                HAVING count(DISTINCT (peer_ip,peer_asn)) > 1 AND count(DISTINCT as_path) > 1)
        """).fetchone() == (4424,)
        assert db.execute("""
            WITH seconds AS (
                SELECT peer_ip,peer_asn,prefix,observed_at, count(DISTINCT as_path) AS paths,
                       countif(event_type='W') AS withdrawals FROM ris_updates GROUP BY ALL
            ), history AS (
                SELECT *, lag(paths) OVER series AS prior_paths, lag(withdrawals) OVER series AS prior_withdrawals
                FROM seconds WINDOW series AS (PARTITION BY peer_ip,peer_asn,prefix ORDER BY observed_at)
            )
            SELECT sum(withdrawals), sum(withdrawals) FILTER (
                       WHERE paths=0 AND prior_paths=1 AND prior_withdrawals=0),
                   sum(withdrawals) FILTER (WHERE prior_paths IS NULL)
            FROM history
        """).fetchone() == (38759, 26062, 5407)


def ris_reproduction(result):
    source = snapshots.current_snapshot("ris", verify=True)
    with TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        root = snapshots.dataset_root("ris")
        copytree(source.directory, root / "snapshots" / source.id)
        assert ris.prepare(source.id) == result
        pointer = root / "current"
        published_at = pointer.stat().st_mtime_ns
        assert ris.prepare(source.id) == result
        assert pointer.stat().st_mtime_ns == published_at
        ris_population()

        def changed_file(staging):
            file = source.files[0]
            path = staging / file["name"]
            path.write_bytes((source.directory / file["name"]).read_bytes()[:-1])
            return [dict(file, bytes=path.stat().st_size, sha256=snapshots.sha256(path))]

        candidate = snapshots.acquire("ris", source.parameters, changed_file)
        try:
            ris.prepare(candidate)
        except ValueError as exc:
            assert "procedência MRT" in str(exc)
        else:
            raise AssertionError("RIS publicou um arquivo diferente do piloto.")
        assert pointer.stat().st_mtime_ns == published_at and ris.validate() == result

        import duckdb

        path = root / "prepared" / source.id / "updates.parquet"
        changed = path.with_name("changed.parquet")
        with duckdb.connect() as db:
            events = db.read_parquet(str(path))
            events.project("* REPLACE (as_path || ' 64512' AS as_path)").write_parquet(str(changed))
        changed.replace(path)
        try:
            ris.validate()
        except ValueError as exc:
            assert "decodificação independente" in str(exc)
        else:
            raise AssertionError("RIS aceitou eventos Parquet divergentes.")


def ghcn_population(result):
    source = snapshots.read_snapshot("ghcn", result["snapshot_id"])
    stations = {path.name.removesuffix(".csv.gz") for path in (source.directory / "by_station").glob("*.csv.gz")}
    station_rows = []
    for raw in (source.directory / "ghcnd-stations.txt").read_text(encoding="utf-8").splitlines():
        code = raw[:11]
        if code in stations:
            altitude = Decimal(raw[31:37])
            station_rows.append((code, raw[41:71].strip(), Decimal(raw[12:20]), Decimal(raw[21:30]),
                                 altitude if altitude != Decimal("-999.9") else None, raw[80:85].strip() or None))
    published_stations = postgres.query("""
        SELECT json_build_array(station_id, name, latitude, longitude, elevation_m, wmo_id)
        FROM ghcn.stations;
    """)
    assert {tuple(json.loads(row, parse_float=Decimal)) for row in published_stations.splitlines()} == set(station_rows)
    expected = Counter()
    for file in sorted((source.directory / "by_station").glob("*.csv.gz")):
        with gzip.open(file, "rt", encoding="ascii", newline="") as stream:
            for station, day, element, value, mflag, qflag, source_flag, _ in csv.reader(stream):
                if "19910101" <= day <= "20201231" and element in {"PRCP", "TMAX", "TMIN"}:
                    expected[station, date.fromisoformat(day).isoformat(), element,
                             value if value != "-9999" else "", mflag, qflag, source_flag] += 1
    observed = postgres.query("""
        COPY (SELECT station_id, observed_on, element, value_tenths,
                     measurement_flag, quality_flag, source_flag
              FROM ghcn.daily
              WHERE coalesce(value_tenths::text, measurement_flag, quality_flag, source_flag) IS NOT NULL)
        TO STDOUT WITH (FORMAT csv);
    """)
    assert Counter(map(tuple, csv.reader(observed.splitlines()))) == expected
    assert sum(expected.values()) == result["measured"] == 91704
    assert result["flagged"] == 36 and result["usable"] == 91668
    assert postgres.query("""
        WITH months AS (
            SELECT station_id, element, date_trunc('month', observed_on) AS month,
                   count(*) AS days, max(extract(day FROM observed_on)) AS last_day
            FROM ghcn.daily GROUP BY 1, 2, 3
        )
        SELECT (SELECT count(*) FROM ghcn.stations) = 6
           AND (SELECT count(*) FROM ghcn.daily) = 177382
           AND (SELECT min(observed_on) = date '1991-01-01'
                       AND max(observed_on) = date '2020-12-31'
                       AND count(*) FILTER (WHERE observed_on = date '2000-02-29') > 0
                       AND bool_and(s.station_id IS NOT NULL)
                       AND count(*) FILTER (WHERE value IS DISTINCT FROM value_tenths * 0.1
                          OR unit <> CASE WHEN element = 'PRCP' THEN 'mm' ELSE '°C' END) = 0
                FROM ghcn.daily LEFT JOIN ghcn.stations s USING (station_id))
           AND (SELECT bool_and(days = last_day AND
                        last_day = extract(day FROM month + interval '1 month - 1 day')) FROM months);
    """) == "t"
    assert postgres.query("""
        WITH rain_months AS (
            SELECT station_id, date_trunc('month', observed_on) AS month
            FROM ghcn.daily
            WHERE element = 'PRCP' AND value IS NOT NULL AND quality_flag IS NULL
              AND station_id IN ('BR00E3-0520', 'BRM00082193')
            GROUP BY 1, 2 HAVING count(*) >= 0.9 * extract(day FROM
                date_trunc('month', observed_on) + interval '1 month - 1 day')
        ), temperature_days AS (
            SELECT observed_on FROM ghcn.daily
            WHERE station_id IN ('BR037041370', 'BR038983570') AND element IN ('TMAX', 'TMIN')
              AND value IS NOT NULL AND quality_flag IS NULL
            GROUP BY observed_on HAVING count(*) = 4
        ), annual_extremes AS (
            SELECT extract(year FROM observed_on) AS year, min(value) AS raw,
                   min(value) FILTER (WHERE quality_flag IS NULL) AS screened
            FROM ghcn.daily WHERE station_id = 'BRM00083208' AND element = 'TMIN' GROUP BY 1
        )
        SELECT (SELECT count(DISTINCT extract(month FROM a.month)) = 12
                FROM rain_months a JOIN rain_months b USING (month) WHERE a.station_id < b.station_id)
           AND (SELECT count(*) = 599 FROM temperature_days)
           AND (SELECT count(*) FILTER (WHERE raw <> screened) = 2 FROM annual_extremes);
    """) == "t"


def ghcn_reproduction(result):
    source = snapshots.read_snapshot("ghcn", result["snapshot_id"], verify=True)
    with database(), TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        root = snapshots.dataset_root("ghcn") / "snapshots"
        copytree(source.directory, root / source.id)
        assert ghcn.prepare(source.id) == result
        assert unchanged_postgres(ghcn) == result
        ghcn_population(result)
        published_at = postgres.query("SELECT published_at FROM ghcn.dataset;")

        def changed_file(staging):
            name = "all/BR00E3-0520.dly"
            for entry in source.files:
                path = staging / entry["name"]
                path.parent.mkdir(parents=True, exist_ok=True)
                copyfile(source.directory / entry["name"], path)
                if entry["name"] != name:
                    yield entry
                    continue
                lines = path.read_text(encoding="ascii").splitlines(keepends=True)
                index = next(i for i, line in enumerate(lines) if line.startswith("BR00E3-0520199101PRCP"))
                lines[index] = lines[index][:21] + "99999" + lines[index][26:]
                path.write_text("".join(lines), encoding="ascii")
                yield dict(entry, sha256=snapshots.sha256(path), bytes=path.stat().st_size)

        candidate = snapshots.acquire("ghcn", source.parameters, changed_file)
        postgres.query("""
            CREATE FUNCTION ghcn.reject_candidate() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'GHCN rollback test'; END $$;
            CREATE TRIGGER reject_candidate BEFORE INSERT ON ghcn.observations FOR EACH ROW
            WHEN (NEW.value_tenths = 99999) EXECUTE FUNCTION ghcn.reject_candidate();
        """)
        try:
            ghcn.prepare(candidate)
        except subprocess.CalledProcessError as exc:
            assert "GHCN rollback test" in exc.stderr
        else:
            raise AssertionError("O PostgreSQL aceitou o snapshot candidato.")
        assert postgres.query("SELECT published_at FROM ghcn.dataset;") == published_at
        assert ghcn.validate() == result
        ghcn_population(result)


def bts_reference():
    import polars as pl

    fields = ("FlightDate", "DOT_ID_Reporting_Airline", "Reporting_Airline", "Flight_Number_Reporting_Airline",
              "OriginAirportID", "Origin", "DestAirportID", "Dest", "CRSDepTime", "DepTime", "DepDelay",
              "CRSArrTime", "ArrTime", "ArrDelay", "Cancelled", "CancellationCode", "Diverted",
              "DivReachedDest", "DivArrDelay")
    numbers = (1, 4, 6, 10, 13, 14, 16, 17, 18)
    expected = []
    source = snapshots.current_snapshot("bts", verify=True)
    with TemporaryDirectory() as temporary:
        path = Path(temporary) / "national.csv"
        for file, national_count in zip(source.files, (547271, 634613), strict=True):
            with ZipFile(source.directory / file["name"]) as archive:
                member, = (name for name in archive.namelist() if name.endswith(".csv"))
                with archive.open(member) as stream, path.open("wb") as target:
                    copyfileobj(stream, target)
            national = pl.scan_csv(path, infer_schema=False, row_index_name="record", row_index_offset=1)
            assert national.select(pl.len()).collect(engine="streaming").item() == national_count
            chicago = (national.filter(pl.col("Origin").is_in(["MDW", "ORD"]))
                       .select("record", *fields).collect(engine="streaming").sort("record"))
            for record, *values in chicago.iter_rows():
                values = [value or None for value in values]
                values[0] = date.fromisoformat(values[0])
                for index in numbers:
                    if values[index] is not None:
                        number = Decimal(values[index])
                        assert number == number.to_integral_value()
                        values[index] = int(number)
                expected.append((record, *values))
    with bts.connect() as db:
        assert db.execute("""
            SELECT * FROM bts_flights ORDER BY date_trunc('month', flight_date), source_row
        """).fetchall() == expected


def bts_population():
    with bts.connect() as db:
        assert db.execute("""
            SELECT month(flight_date), origin, count(DISTINCT flight_date), count(*),
                   countif(cancelled = 1), count(DISTINCT cancellation_code), countif(diverted = 1),
                   countif(diversion_reached_destination = 1), countif(diversion_reached_destination = 0),
                   countif(cancelled = 1 AND departure_delay_min IS NOT NULL)
            FROM bts_flights GROUP BY 1, 2 ORDER BY 1, 2
        """).fetchall() == [
            (1, "MDW", 31, 5886, 491, 3, 10, 6, 4, 3),
            (1, "ORD", 31, 20321, 1420, 3, 85, 64, 21, 23),
            (7, "MDW", 31, 7884, 104, 3, 39, 37, 2, 4),
            (7, "ORD", 31, 24531, 640, 3, 108, 102, 6, 57),
        ]
        assert db.execute("""
            SELECT countif(arrival_delay_min IS NOT NULL AND (cancelled = 1 OR diverted = 1)),
                   countif(diversion_arrival_delay_min IS NOT NULL) AS diverted_with_delay,
                   countif((diversion_arrival_delay_min IS NOT NULL) IS DISTINCT FROM
                           coalesce(diverted = 1 AND diversion_reached_destination = 1, false)),
                   countif(actual_departure = '2400'), countif(actual_arrival = '2400')
            FROM bts_flights
        """).fetchall() == [(0, 209, 0, 4, 23)]
        assert db.execute("""
            SELECT origin, count(*) FROM (
                SELECT origin, destination_id, carrier_id
                FROM bts_flights
                WHERE cancelled = 0 AND diverted = 0 AND arrival_delay_min IS NOT NULL
                GROUP BY ALL
                HAVING countif(month(flight_date) = 1) >= 50 AND countif(month(flight_date) = 7) >= 50
                   AND countif(arrival_delay_min < 0) > 0 AND countif(arrival_delay_min >= 15) > 0
            ) GROUP BY origin ORDER BY origin
        """).fetchall() == [("MDW", 38), ("ORD", 115)]


def bts_reproduction(result):
    source = snapshots.current_snapshot("bts", verify=True)
    with TemporaryDirectory() as temporary, patch.dict("os.environ", SQL_LAB_DATA_ROOT=temporary):
        root = snapshots.dataset_root("bts")
        copytree(source.directory, root / "snapshots" / source.id)
        assert bts.prepare(source.id) == result
        pointer = root / "current"
        published_at = pointer.stat().st_mtime_ns
        assert bts.prepare(source.id) == result

        def changed_file(directory):
            for file in source.files:
                name = file["name"]
                path = directory / name
                copyfile(source.directory / name, path)
                if file["month"] == 1:
                    with path.open("ab") as stream:
                        stream.write(b"\x00")
                yield dict(file, bytes=path.stat().st_size, sha256=snapshots.sha256(path))

        candidate = snapshots.acquire("bts", source.parameters, changed_file)
        try:
            bts.prepare(candidate)
        except ValueError as exc:
            assert "diverge do piloto" in str(exc)
        else:
            raise AssertionError("BTS publicou um ZIP diferente do piloto.")
        assert pointer.stat().st_mtime_ns == published_at and bts.validate() == result
        assert not (root / "prepared" / candidate).exists()

        published = root / "prepared" / source.id / "flights.parquet"
        replacement = published.with_name("changed.parquet")
        with bts.connect() as db:
            db.table("bts_flights").project("* REPLACE ((1 - cancelled)::UTINYINT AS cancelled)").write_parquet(
                str(replacement), compression="zstd",
            )
        replacement.replace(published)
        try:
            bts.validate()
        except ValueError as exc:
            assert "divergem da leitura independente" in str(exc)
        else:
            raise AssertionError("BTS aceitou um Parquet com estados alterados.")


def main():
    catalog()
    lab.validate()
    comcat_result = unchanged_postgres(comcat)
    comcat_population()
    tlc_result = tlc.validate()
    pointer = snapshots.dataset_root("tlc") / "current"
    published_at = pointer.stat().st_mtime_ns
    assert tlc.prepare(tlc_result["snapshot_id"]) == tlc_result
    assert pointer.stat().st_mtime_ns == published_at
    tlc_population()
    argo_result = unchanged_postgres(argo)
    argo_population()
    eia930_result = unchanged_postgres(eia930)
    eia930_source_totals(eia930_result["snapshot_id"])
    eia930_population()
    sdss_result = sdss.validate()
    sdss_population(sdss_result)
    sdss_reproduction(sdss_result)
    gaia_result = gaia.validate()
    gaia_population(gaia_result)
    gaia_reproduction(gaia_result)
    sec_result = unchanged_postgres(sec)
    sec_population(sec_result)
    sec_reproduction(sec_result)
    ris_result = ris.validate()
    ris_population()
    ris_reproduction(ris_result)
    ghcn_result = unchanged_postgres(ghcn)
    ghcn_population(ghcn_result)
    ghcn_reproduction(ghcn_result)
    bts_result = bts.validate()
    bts_reference()
    bts_population()
    bts_reproduction(bts_result)
    cms_result = cms_acceptance.run()
    faf_result = faf_acceptance.run()
    opsd_result = opsd_acceptance.run()
    bea_result = bea_acceptance.run()
    exoplanets_result = exoplanets_acceptance.run()
    world_bank_result = world_bank_acceptance.run()
    mrts_result = mrts_acceptance.run()
    m3_result = m3_acceptance.run()
    icoads_result = icoads_acceptance.run()
    bls_cpi_result = bls_cpi_acceptance.run()
    nhtsa_result = nhtsa_acceptance.run()
    postgres_failure()
    tlc_failure()
    eia930_failure(eia930_result["snapshot_id"])
    print("PASS: local data, prerequisites, repeatable publication and rollback")
    print(comcat_result)
    print(tlc_result)
    print(argo_result)
    print(eia930_result)
    print(sdss_result)
    print(gaia_result)
    print(sec_result)
    print(ris_result)
    print(ghcn_result)
    print(bts_result)
    print(cms_result)
    print(faf_result)
    print(opsd_result)
    print(bea_result)
    print(exoplanets_result)
    print(world_bank_result)
    print(mrts_result)
    print(m3_result)
    print(icoads_result)
    print(bls_cpi_result)
    print(nhtsa_result)


if __name__ == "__main__":
    main()
