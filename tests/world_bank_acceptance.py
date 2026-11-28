"""Check the WDI export against a separate XML query and PostgreSQL offline."""

from argparse import ArgumentParser
from collections import Counter
from decimal import Decimal
from itertools import product
from shutil import copyfile, copytree
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree

from integration import database, lab
from real_data import postgres, snapshots, world_bank


COUNTRIES = ("ARG", "BRA", "CHL", "COL", "MEX", "PER")
POPULATION, LIFE, GDP = "SP.POP.TOTL", "SP.DYN.LE00.IN", "NY.GDP.PCAP.KD"
YEARS = range(2000, 2025)


def reference(snapshot):
    root = ElementTree.parse(snapshot.directory / "observations.xml").getroot()
    assert (root.get("page"), root.get("pages"), root.get("total")) == ("1", "1", "450")
    ns = {"wb": "http://www.worldbank.org"}
    rows = {}
    for entry in root.findall("wb:data", ns):
        key = (entry.findtext("wb:countryiso3code", namespaces=ns),
               entry.find("wb:indicator", ns).attrib["id"], int(entry.findtext("wb:date", namespaces=ns)))
        assert key not in rows
        value = Decimal(entry.findtext("wb:value", namespaces=ns))
        assert value.is_finite() and value > 0
        rows[key] = value
    assert rows.keys() == set(product(COUNTRIES, (POPULATION, LIFE, GDP), YEARS))
    return rows, root.attrib["lastupdated"]


def published_rows():
    records = {}
    for line in postgres.query("SELECT country_code, indicator_code, year, value FROM world_bank.observations;").splitlines():
        country, indicator, year, value = line.split("|")
        key = country, indicator, int(year)
        assert key not in records
        records[key] = Decimal(value)
    return records


def population(rows):
    assert len({rows[country, POPULATION, 2024] for country in COUNTRIES}) == 6
    assert all(rows[country, POPULATION, year] == int(rows[country, POPULATION, year])
               for country, year in product(COUNTRIES, YEARS))
    assert all(len({rows[country, indicator, year] for country in COUNTRIES}) == 6
               for indicator, year in product((LIFE, GDP), (2000, 2024)))

    declines = Counter(country for country, year in product(COUNTRIES, range(2001, 2025))
                       if all(rows[country, i, year] < rows[country, i, year - 1] for i in (LIFE, GDP)))
    assert len(declines) == 6 and sum(declines.values()) == 12

    def among_leaders(country, year):
        return all(sum(rows[other, i, year] > rows[country, i, year] for other in COUNTRIES) < 2
                   for i in (LIFE, GDP))

    starts = Counter(country for country, year in product(COUNTRIES, YEARS)
                     if among_leaders(country, year) and (year == 2000 or not among_leaders(country, year - 1)))
    assert len(starts) == 2 and max(starts.values()) > 1


def alternate_snapshot(source):
    def collect(directory):
        for entry in source.files:
            name = entry["name"]
            target = directory / name
            target.parent.mkdir(parents=True, exist_ok=True)
            copyfile(source.directory / name, target)
            if name == "observations.xml":
                with target.open("ab") as stream:
                    stream.write(b"\n")
            yield dict(entry, bytes=target.stat().st_size, sha256=snapshots.sha256(target))

    return snapshots.acquire("world_bank", source.parameters, collect)


def verify_snapshot(snapshot_id):
    source = snapshots.read_snapshot("world_bank", snapshot_id, verify=True)
    expected, updated = reference(source)
    with database(), TemporaryDirectory(prefix="wdi-") as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        target = snapshots.dataset_root("world_bank") / "snapshots" / source.id
        copytree(source.directory, target)
        result = world_bank.prepare(source.id)
        assert result == dict(snapshot_id=source.id, observation_rows=450, country_count=6,
                              indicator_count=3, year_count=25, last_updated=updated)
        assert published_rows() == expected
        population(expected)
        publication = postgres.query("SELECT snapshot_id, published_at FROM world_bank.dataset;")
        assert world_bank.prepare(source.id) == result
        assert postgres.query("SELECT snapshot_id, published_at FROM world_bank.dataset;") == publication

        changed = target / "data" / "SP.POP.TOTL.json"
        with changed.open("ab") as stream:
            stream.write(b"\n")
        try:
            world_bank.prepare(source.id)
        except ValueError as exc:
            assert "Arquivo divergente do manifesto" in str(exc)
        else:
            raise AssertionError("A preparação aceitou uma entrada com checksum divergente.")
        copyfile(source.directory / "data" / "SP.POP.TOTL.json", changed)

        alternate = alternate_snapshot(source)
        assert alternate != source.id
        postgres.query("""
            CREATE FUNCTION world_bank.reject_test() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'Falha de inserção para teste'; END; $$;
            CREATE TRIGGER reject_test BEFORE INSERT ON world_bank.observations
            FOR EACH STATEMENT EXECUTE FUNCTION world_bank.reject_test();
        """)
        try:
            world_bank.prepare(alternate)
        except subprocess.CalledProcessError as exc:
            assert "Falha de inserção para teste" in exc.stderr
        else:
            raise AssertionError("A preparação ignorou a falha de inserção na tabela de destino.")
        assert postgres.query("SELECT snapshot_id, published_at FROM world_bank.dataset;") == publication
        assert world_bank.validate() == result and published_rows() == expected

        postgres.query("UPDATE world_bank.observations SET value=value+1 WHERE country_code='BRA' AND year=2024;")
        try:
            world_bank.validate()
        except subprocess.CalledProcessError as exc:
            assert "Dados publicados divergem do snapshot" in exc.stderr
        else:
            raise AssertionError("A validação aceitou alterações nos dados publicados.")
    return result


def run():
    result = world_bank.validate()
    source = snapshots.read_snapshot("world_bank", result["snapshot_id"], verify=True)
    expected, updated = reference(source)
    assert published_rows() == expected and result["last_updated"] == updated
    assert verify_snapshot(source.id) == result
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="Verifica o snapshot em um banco descartável antes de instalá-lo.")
    args = parser.parse_args()
    print(verify_snapshot(args.snapshot) if args.snapshot else run())
    print("PASS: WDI XML coverage, PostgreSQL comparison and offline reproduction")
