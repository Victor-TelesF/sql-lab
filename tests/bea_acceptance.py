"""Check the BEA publication against the original XLSX cells and release tables offline."""

from datetime import date, datetime
from decimal import Decimal
import json
from pathlib import PurePosixPath
import re
from shutil import copyfile, copytree
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile

from integration import database, lab
from real_data import bea, postgres, snapshots


def archive_cells(path):
    """Read the NIPA data without Calamine or the loader's sheet coordinates."""
    with ZipFile(path) as zipfile:
        book = ElementTree.fromstring(zipfile.read("xl/workbook.xml"))
        links = ElementTree.fromstring(zipfile.read("xl/_rels/workbook.xml.rels"))
        strings = ElementTree.fromstring(zipfile.read("xl/sharedStrings.xml"))
        strings = ["".join(node.itertext()) for node in strings]
        rels = {link.attrib["Id"]: link.attrib["Target"] for link in links}
        for sheet in book.find("{*}sheets"):
            if sheet.attrib["name"] not in ("T10101-Q", "T10106-Q"):
                continue
            target = rels[sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]]
            member = target.lstrip("/") if target.startswith("/") else str(PurePosixPath("xl", target))
            xml = ElementTree.fromstring(zipfile.read(member))
            cells = {}
            for cell in xml.iterfind(".//{*}c"):
                value = cell.findtext("{*}v")
                if value is not None:
                    cells[cell.attrib["r"]] = strings[int(value)] if cell.attrib.get("t") == "s" else value
            yield sheet.attrib["name"], cells


def exact_values(path):
    vintages = {}
    for sheet, cells in archive_cells(path):
        code = "A191RX" if sheet == "T10106-Q" else "A191RL"
        row = next(re.fullmatch(r"C(\d+)", key)[1] for key, v in cells.items() if v == code)
        units = next(v for v in cells.values() if v.endswith("Seasonally adjusted at annual rates"))
        published = next(v for v in cells.values() if v.startswith("Data published "))
        date_value = datetime.strptime(published[15:], "%B %d, %Y").date().isoformat()
        values = {}
        for key, value in cells.items():
            if re.fullmatch(r"202[34]Q[1-4]", value):
                column = re.match(r"[A-Z]+", key)[0]
                values[value] = Decimal(cells[f"{column}{row}"])
        vintages[sheet] = (date_value, units, values)
    return vintages


def news_values(path):
    from python_calamine import CalamineWorkbook

    with CalamineWorkbook.from_path(path) as workbook:
        header = workbook.get_sheet_by_name("Contents").to_python(nrows=1)[0]
        assert header[0] == "Release Date"
        published = datetime.strptime(header[2], "%B %d, %Y").date().isoformat()
        tables = []
        for number in (1, 3):
            rows = workbook.get_sheet_by_name(f"Table {number}").to_python(nrows=12)
            index = next(i for i, row in enumerate(rows) if row[0] == 1 and "Gross domestic product" in row[1])
            selected = {}
            for unit, frequency, year, quarter, value in zip(*rows[index - 4:index + 1], strict=True):
                label = str(quarter).split()[0] if quarter else ""
                if not re.fullmatch(r"Q[1-4]", label) or frequency != "Seasonally adjusted at annual rates":
                    continue
                unit_year = re.fullmatch(r"Billions of chained \((\d{4})\) dollars", str(unit))
                if number == 1 or unit_year:
                    key = f"{int(year)}{label}"
                    assert key not in selected
                    selected[key] = (Decimal(str(value)), int(unit_year[1]) if unit_year else None)
            tables.append(selected)
    return published, *tables


def reference(source, records):
    rate_checks = level_checks = 0
    expected = {}
    for file in source.files:
        name = file["name"]
        if not name.endswith("-archive.xlsx"):
            continue
        published = name[:10]
        sheets = exact_values(source.directory / name)
        level_date, unit, levels = sheets["T10106-Q"]
        rate_date, rate_unit, rates = sheets["T10101-Q"]
        reference_year = int(re.search(r"Millions of chained \((\d{4})\) dollars", unit)[1])
        news_date, rates_news, levels_news = news_values(source.directory / f"{published}-news.xlsx")
        assert level_date == rate_date == news_date == published
        assert rate_unit.startswith("[Percent]") and levels.keys() == rates.keys()
        for quarter, level in levels.items():
            rate = rates[quarter].quantize(Decimal("0.1"))
            assert abs(rate - rates[quarter]) < Decimal("1e-12") and rate == rates_news[quarter][0]
            rate_checks += 1
            if quarter in levels_news:
                rounded_level, news_year = levels_news[quarter]
                assert abs(rounded_level * 1000 - level) <= 50 and news_year == reference_year
                level_checks += 1
            year, number = quarter.split("Q")
            observed = date(int(year), (int(number) - 1) * 3 + 1, 1).isoformat()
            assert level == level.to_integral_value()
            expected[published, observed] = (reference_year, int(level), rate)
    assert (len(expected), rate_checks, level_checks) == (108, 108, 90)
    assert records == expected


def published_rows():
    raw = postgres.query("""
        SELECT json_build_array(released_on, observed_quarter, reference_year, real_gdp_million, annualized_growth_pct)
        FROM bea.gdp JOIN bea.releases USING (released_on);
    """)
    records = {}
    for row in raw.splitlines():
        released, observed, ref, value, rate = json.loads(row, parse_float=Decimal)
        assert (released, observed) not in records
        records[released, observed] = (ref, value, rate)
    return records


def population():
    assert postgres.query("""
        SELECT count(*) = 24 AND count(DISTINCT release_quarter) = 8
            AND count(*) FILTER (WHERE reference_year = 2012) = 5
            AND count(*) FILTER (WHERE historical_update IS NOT NULL) = 2
            AND bool_and(released_on > release_quarter + interval '3 months')
        FROM bea.releases;
    """) == "t"
    assert postgres.query("""
        WITH transitions AS (
            SELECT observed_quarter, released_on, release_quarter, annualized_growth_pct,
                   lag(annualized_growth_pct) OVER quarter_versions AS previous_rate,
                   reference_year, lag(reference_year) OVER quarter_versions AS previous_reference,
                   real_gdp_million, lag(real_gdp_million) OVER quarter_versions AS previous_level
            FROM bea.gdp JOIN bea.releases USING (released_on)
            WINDOW quarter_versions AS (PARTITION BY observed_quarter ORDER BY released_on)
        )
        SELECT count(*) FILTER (WHERE previous_rate <> annualized_growth_pct),
               count(*) FILTER (WHERE previous_rate <> annualized_growth_pct AND observed_quarter < release_quarter),
               count(*) FILTER (WHERE previous_reference = reference_year AND previous_level <> real_gdp_million),
               count(DISTINCT observed_quarter) FILTER (WHERE released_on <= DATE '2024-06-26'),
               count(DISTINCT observed_quarter) FILTER (WHERE released_on <= DATE '2024-09-26')
        FROM transitions;
    """) == "18|6|20|5|6"
    assert postgres.query("""
        SELECT string_agg(annualized_growth_pct::text, ',' ORDER BY released_on)
        FROM bea.gdp JOIN bea.releases USING (released_on)
        WHERE observed_quarter = DATE '2023-01-01' AND observed_quarter = release_quarter;
    """) == "1.1,1.3,2.0"


def reproduction(source, result, records):
    with database(), TemporaryDirectory() as directory, patch.dict("os.environ", SQL_LAB_DATA_ROOT=directory):
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        target = snapshots.dataset_root("bea") / "snapshots" / source.id
        copytree(source.directory, target)
        assert bea.prepare(source.id) == result
        assert published_rows() == records
        published = postgres.query("SELECT snapshot_id, published_at FROM bea.dataset;")
        assert bea.prepare(source.id) == result
        assert postgres.query("SELECT snapshot_id, published_at FROM bea.dataset;") == published

        name = "2023-04-27-archive.xlsx"
        with (target / name).open("ab") as stream:
            stream.write(b"\n")
        try:
            bea.prepare(source.id)
        except ValueError as exc:
            assert "Arquivo divergente do manifesto" in str(exc)
        else:
            raise AssertionError("O BEA aceitou um XLSX com checksum divergente.")
        copyfile(source.directory / name, target / name)
        assert postgres.query("SELECT snapshot_id, published_at FROM bea.dataset;") == published
        assert bea.validate() == result

        for statement in (
            "UPDATE bea.gdp SET observed_quarter='2023-04-01' WHERE released_on='2023-04-27'",
            "UPDATE bea.releases SET release_quarter='2022-10-01' WHERE released_on='2023-04-27'",
        ):
            try:
                postgres.query(statement)
            except subprocess.CalledProcessError as exc:
                assert "Trimestre observado posterior" in exc.stderr
            else:
                raise AssertionError("Observação posterior ao trimestre da divulgação.")

        postgres.query("""
            UPDATE bea.gdp SET real_gdp_million = real_gdp_million + 1
            WHERE released_on = DATE '2023-04-27';
        """)
        try:
            bea.validate()
        except subprocess.CalledProcessError as exc:
            assert "Dados publicados divergem do snapshot" in exc.stderr
        else:
            raise AssertionError("A validação aceitou um nível de PIB alterado no PostgreSQL.")


def run():
    result = bea.validate()
    source = snapshots.read_snapshot("bea", result["snapshot_id"], verify=True)
    records = published_rows()
    reference(source, records)
    population()
    reproduction(source, result, records)
    return result


if __name__ == "__main__":
    print(run())
    print("PASS: BEA dates, coverage, independent XLSX comparison and offline reproduction")
