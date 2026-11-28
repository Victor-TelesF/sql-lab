"""Compare the PostgreSQL recorte with both NASA TAP exports offline."""

from collections import Counter
import csv
from decimal import Decimal
import json
from shutil import copyfile, copytree
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

from integration import database, lab
from real_data import exoplanets, postgres, snapshots


def reference(source):
    def number(value):
        return Decimal(value) if value else None

    with (source.directory / "planets.csv").open(encoding="utf-8", newline="") as stream:
        records = {
            r["pl_name"]: (
                r["hostname"], int(r["disc_year"]), r["discoverymethod"], r["disc_facility"] or None,
                int(r["sy_pnum"]), number(r["sy_dist"]), r["sy_dist_reflink"] or None,
                number(r["pl_orbper"]), r["pl_orbper_reflink"] or None, number(r["pl_rade"]),
                r["pl_rade_reflink"] or None,
            )
            for r in csv.DictReader(stream)
        }
    with (source.directory / "coverage.csv").open(encoding="utf-8", newline="") as stream:
        coverage = {int(r["disc_year"]): int(r["planet_count"]) for r in csv.DictReader(stream)}
    assert sorted(coverage) == list(range(2015, 2025))
    assert Counter(record[1] for record in records.values()) == coverage
    assert len(records) == 4061
    return records


def published_rows():
    rows = postgres.query("""
        SELECT json_build_array(planet_name, host_name, discovery_year, discovery_method,
            discovery_facility, catalog_planet_count, distance_pc, distance_reference,
            orbital_period_days, orbital_period_reference, radius_earth, radius_reference)
        FROM exoplanets.planets JOIN exoplanets.hosts USING (host_name);
    """)
    records = {}
    for line in rows.splitlines():
        name, *values = json.loads(line, parse_float=Decimal)
        assert name not in records
        records[name] = tuple(values)
    return records


def population():
    assert postgres.query("""
        SELECT count(DISTINCT discovery_year), count(DISTINCT discovery_method),
               count(DISTINCT host_name), count(DISTINCT discovery_facility),
               count(*) FILTER (WHERE distance_pc IS NULL),
               count(*) FILTER (WHERE orbital_period_days IS NULL),
               count(*) FILTER (WHERE radius_earth IS NULL)
        FROM exoplanets.planets JOIN exoplanets.hosts USING (host_name);
    """) == "10|11|3403|61|24|237|20"
    assert postgres.query("""
        SELECT count(*) FROM (
            SELECT discovery_method FROM exoplanets.planets
            WHERE discovery_method IN ('Transit', 'Radial Velocity')
            GROUP BY discovery_method
            HAVING count(orbital_period_days) > 1 AND count(radius_earth) > 1
        ) covered;
    """) == "2"
    assert postgres.query("""
        WITH per_host AS (
            SELECT host_name, count(*) AS present FROM exoplanets.planets GROUP BY host_name
        )
        SELECT count(*) FILTER (WHERE present = catalog_planet_count),
               count(*) FILTER (WHERE present < catalog_planet_count),
               count(*) FILTER (WHERE present > catalog_planet_count)
        FROM per_host JOIN exoplanets.hosts USING (host_name);
    """) == "3234|169|0"
    assert postgres.query("""
        SELECT count(*), count(*) FILTER (WHERE newer.orbital_period_days < older.orbital_period_days)
        FROM exoplanets.planets older JOIN exoplanets.planets newer USING (host_name)
        WHERE older.discovery_year < newer.discovery_year
          AND older.orbital_period_days IS NOT NULL AND newer.orbital_period_days IS NOT NULL;
    """) == "244|102"


def invalid_snapshot(source, *, conflicting_host=False):
    def collect(directory):
        for file in source.files:
            name = file["name"]
            target = directory / name
            copyfile(source.directory / name, target)
            if name == "planets.csv":
                with target.open(encoding="utf-8", newline="") as stream:
                    rows = list(csv.reader(stream))
                if conflicting_host:
                    host = rows[0].index("hostname")
                    count = rows[0].index("sy_pnum")
                    duplicates = Counter(row[host] for row in rows[1:])
                    row = next(row for row in rows[1:] if duplicates[row[host]] > 1)
                    row[count] = str(int(row[count]) + 1)
                else:
                    rows[1][rows[0].index("pl_rade")] = "-1"
                with target.open("w", encoding="utf-8", newline="") as stream:
                    csv.writer(stream).writerows(rows)
            yield dict(file, bytes=target.stat().st_size, sha256=snapshots.sha256(target))

    return snapshots.acquire("exoplanets", source.parameters, collect)


def reproduction(source, result, expected):
    with database(), TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        target = snapshots.dataset_root("exoplanets") / "snapshots" / source.id
        copytree(source.directory, target)
        assert exoplanets.prepare(source.id) == result
        publication = postgres.query("SELECT snapshot_id, published_at FROM exoplanets.dataset;")
        assert exoplanets.prepare(source.id) == result

        with (target / "planets.csv").open("ab") as stream:
            stream.write(b"\n")
        try:
            exoplanets.prepare(source.id)
        except ValueError as exc:
            assert "Arquivo divergente do manifesto" in str(exc)
        else:
            raise AssertionError("A preparação aceitou um CSV com checksum divergente.")
        copyfile(source.directory / "planets.csv", target / "planets.csv")

        try:
            exoplanets.prepare(invalid_snapshot(source))
        except subprocess.CalledProcessError as exc:
            assert "planets_radius_earth_check" in exc.stderr
        else:
            raise AssertionError("A preparação aceitou um raio negativo.")
        try:
            exoplanets.prepare(invalid_snapshot(source, conflicting_host=True))
        except ValueError as exc:
            assert "Atributos divergentes do hospedeiro" in str(exc)
        else:
            raise AssertionError("A preparação aceitou dois totais para o mesmo hospedeiro.")
        assert postgres.query("SELECT snapshot_id, published_at FROM exoplanets.dataset;") == publication
        assert exoplanets.validate() == result
        assert published_rows() == expected

        postgres.query("UPDATE exoplanets.planets SET radius_earth = 1 WHERE radius_earth IS NULL;")
        try:
            exoplanets.validate()
        except subprocess.CalledProcessError as exc:
            assert "Dados publicados divergem do snapshot" in exc.stderr
        else:
            raise AssertionError("A validação aceitou alterações nos dados publicados.")


def run():
    result = exoplanets.validate()
    source = snapshots.read_snapshot("exoplanets", result["snapshot_id"], verify=True)
    expected = reference(source)
    assert published_rows() == expected
    population()
    reproduction(source, result, expected)
    return result


if __name__ == "__main__":
    print(run())
    print("PASS: NASA TAP coverage, full comparison and offline reproduction")
