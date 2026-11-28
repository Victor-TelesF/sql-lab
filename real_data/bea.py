"""Load dated estimates of quarterly U.S. real GDP from BEA's NIPA archive."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
import re

from . import postgres, snapshots


SOURCE = "bea"
ARCHIVE = "https://apps.bea.gov/HistData/Files/Releases/GDP_and_PI"
NEWS = "https://www.bea.gov"
QUARTERS = tuple(f"{year}Q{quarter}" for year in (2023, 2024) for quarter in range(1, 5))
METHOD_UPDATES = {"2023-09-28": "comprehensive", "2024-09-26": "annual"}
LEVEL_SHEET = "T10106-Q"
RATE_SHEET = "T10101-Q"
SAAR = "Seasonally adjusted at annual rates"


@dataclass(frozen=True)
class Release:
    published: str
    quarter: str
    estimate: str
    folder: str
    announcement: str
    tables: str

    @property
    def archive_url(self):
        return f"{ARCHIVE}/{self.quarter[:4]}/{self.quarter[4:]}/{self.folder}/Section1all_xls.xlsx"

    @property
    def announcement_url(self):
        return f"{NEWS}/news/{self.announcement}"

    @property
    def tables_url(self):
        return f"{NEWS}/sites/default/files/{self.tables}"


RELEASES = (
    Release("2023-04-27", "2023Q1", "advance", "Advance_April-28-2023",
            "2023/gross-domestic-product-first-quarter-2023-advance-estimate",
            "2023-04/gdp1q23_adv.xlsx"),
    Release("2023-05-25", "2023Q1", "second", "Second_May-26-2023",
            "2023/gross-domestic-product-second-estimate-corporate-profits-preliminary-estimate-first",
            "2023-05/gdp1q23_2nd.xlsx"),
    Release("2023-06-29", "2023Q1", "third", "Third_June-20-2023",
            "2023/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-and-gdp-industry",
            "2023-06/gdp1q23_3rd.xlsx"),
    Release("2023-07-27", "2023Q2", "advance", "Advance_July-28-2023",
            "2023/gross-domestic-product-second-quarter-2023-advance-estimate",
            "2023-07/gdp2q23_adv.xlsx"),
    Release("2023-08-30", "2023Q2", "second", "Second_August-31-2023",
            "2023/gross-domestic-product-second-quarter-2023-second-estimate-and-corporate-profits",
            "2023-08/gdp2q23_2nd.xlsx"),
    Release("2023-09-28", "2023Q2", "third", "Third_September-29-2023",
            "2023/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-second-quarter",
            "2023-09/gdp2q23_3rd.xlsx"),
    Release("2023-10-26", "2023Q3", "advance", "Advance_October-27-2023",
            "2023/gross-domestic-product-third-quarter-2023-advance-estimate",
            "2023-10/gdp3q23_adv.xlsx"),
    Release("2023-11-29", "2023Q3", "second", "Second_November-30-2023",
            "2023/gross-domestic-product-second-estimate-corporate-profits-preliminary-estimate-third",
            "2023-11/gdp3q23_2nd.xlsx"),
    Release("2023-12-21", "2023Q3", "third", "Third_December-22-2023",
            "2023/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-and-gdp",
            "2023-12/gdp3q23_3rd.xlsx"),
    Release("2024-01-25", "2023Q4", "advance", "Advance_January-25-2024",
            "2024/gross-domestic-product-fourth-quarter-and-year-2023-advance-estimate",
            "2024-01/gdp4q23-adv.xlsx"),
    Release("2024-02-28", "2023Q4", "second", "Second_February-29-2024",
            "2024/gross-domestic-product-fourth-quarter-and-year-2023-second-estimate",
            "2024-02/gdp4q23-2nd.xlsx"),
    Release("2024-03-28", "2023Q4", "third", "Third_March-29-2024",
            "2024/gross-domestic-product-fourth-quarter-and-year-2023-third-estimate-gdp-industry-and",
            "2024-03/gdp4q23-3rd.xlsx"),
    Release("2024-04-25", "2024Q1", "advance", "Advance_April-26-2024",
            "2024/gross-domestic-product-first-quarter-2024-advance-estimate",
            "2024-04/gdp1q24-adv.xlsx"),
    Release("2024-05-30", "2024Q1", "second", "Second_May-31-2024",
            "2024/gross-domestic-product-first-quarter-2024-second-estimate-and-corporate-profits",
            "2024-05/gdp1q24-2nd.xlsx"),
    Release("2024-06-27", "2024Q1", "third", "Third_June-28-2024",
            "2024/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-and-gdp-industry",
            "2024-06/gdp1q24-3rd.xlsx"),
    Release("2024-07-25", "2024Q2", "advance", "Advance_July-26-2024",
            "2024/gross-domestic-product-second-quarter-2024-advance-estimate",
            "2024-07/gdp2q24-adv.xlsx"),
    Release("2024-08-29", "2024Q2", "second", "Second_August-30-2024",
            "2024/gross-domestic-product-second-estimate-corporate-profits-preliminary-estimate-second",
            "2024-08/gdp2q24-2nd.xlsx"),
    Release("2024-09-26", "2024Q2", "third", "Third_September-27-2024",
            "2024/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-and-gdp-0",
            "2024-09/gdp2q24-3rd.xlsx"),
    Release("2024-10-30", "2024Q3", "advance", "Advance_October-31-2024",
            "2024/gross-domestic-product-third-quarter-2024-advance-estimate",
            "2024-10/gdp3q24-adv.xlsx"),
    Release("2024-11-27", "2024Q3", "second", "Second_November-27-2024",
            "2024/gross-domestic-product-third-quarter-2024-second-estimate-and-corporate-profits",
            "2024-11/gdp3q24-2nd.xlsx"),
    Release("2024-12-19", "2024Q3", "third", "Third_December-20-2024",
            "2024/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-and-gdp-1",
            "2024-12/gdp3q24-3rd.xlsx"),
    Release("2025-01-30", "2024Q4", "advance", "Advance_January-31-2025",
            "2025/gross-domestic-product-4th-quarter-and-year-2024-advance-estimate",
            "2025-01/gdp4q24-adv.xlsx"),
    Release("2025-02-27", "2024Q4", "second", "Second_February-28-2025",
            "2025/gross-domestic-product-4th-quarter-and-year-2024-second-estimate",
            "2025-02/gdp4q24-2nd.xlsx"),
    Release("2025-03-27", "2024Q4", "third", "Third_March-28-2025",
            "2025/gross-domestic-product-4th-quarter-and-year-2024-third-estimate-gdp-industry-and",
            "2025-03/gdp4q24-3rd.xlsx"),
)
FILES = {
    f"{release.published}-{kind}.xlsx": url
    for release in RELEASES
    for kind, url in (("archive", release.archive_url), ("news", release.tables_url))
}
PARAMETERS = dict(quarters=list(QUARTERS), estimates=["advance", "second", "third"],
                  first_release=RELEASES[0].published, last_release=RELEASES[-1].published,
                  series=["A191RX", "A191RL"], frequency="quarterly", seasonal_adjustment="SAAR")
RELEASE_COLUMNS = ("released_on", "release_quarter", "estimate", "historical_update", "reference_year",
                   "announcement_url")
GDP_COLUMNS = ("released_on", "observed_quarter", "real_gdp_million", "annualized_growth_pct")
STRUCTURE = """
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_class WHERE oid=to_regclass('bea.releases') AND relkind='v') THEN
        DROP VIEW bea.releases;
    END IF;
END $$;
CREATE TABLE IF NOT EXISTS bea.releases (
    released_on date PRIMARY KEY,
    release_quarter date NOT NULL CHECK (release_quarter = date_trunc('quarter', release_quarter)::date),
    estimate text NOT NULL CHECK (estimate IN ('advance', 'second', 'third')),
    historical_update text CHECK (historical_update IN ('comprehensive', 'annual')),
    reference_year smallint NOT NULL CHECK (reference_year IN (2012, 2017)),
    announcement_url text NOT NULL CHECK (announcement_url <> ''),
    UNIQUE (release_quarter, estimate),
    CHECK (historical_update IS NULL OR estimate = 'third'),
    CHECK (release_quarter + interval '3 months' <= released_on)
);
CREATE TABLE IF NOT EXISTS bea.gdp (
    released_on date NOT NULL REFERENCES bea.releases,
    observed_quarter date NOT NULL CHECK (observed_quarter = date_trunc('quarter', observed_quarter)::date),
    real_gdp_million bigint NOT NULL CHECK (real_gdp_million > 0),
    annualized_growth_pct numeric(6,1) NOT NULL CHECK (annualized_growth_pct > -100),
    PRIMARY KEY (released_on, observed_quarter)
);
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_attribute WHERE attrelid='bea.gdp'::regclass
               AND attname='release_quarter' AND NOT attisdropped) THEN
        INSERT INTO bea.releases
        SELECT DISTINCT released_on, release_quarter, estimate, historical_update, reference_year, announcement_url
        FROM bea.gdp;
        ALTER TABLE bea.gdp
            ADD FOREIGN KEY (released_on) REFERENCES bea.releases,
            DROP COLUMN release_quarter,
            DROP COLUMN estimate,
            DROP COLUMN historical_update,
            DROP COLUMN reference_year,
            DROP COLUMN announcement_url;
    END IF;
END $$;

-- Keep the former row constraint across the two relations.
CREATE OR REPLACE FUNCTION bea.check_observed_quarter() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    latest_quarter date;
BEGIN
    IF TG_TABLE_NAME = 'gdp' THEN
        SELECT release_quarter INTO latest_quarter FROM bea.releases
        WHERE released_on=NEW.released_on FOR SHARE;
        IF NEW.observed_quarter > latest_quarter THEN
            RAISE EXCEPTION 'Trimestre observado posterior ao da divulgação' USING ERRCODE='check_violation';
        END IF;
    ELSIF EXISTS (SELECT FROM bea.gdp WHERE released_on=OLD.released_on AND observed_quarter>NEW.release_quarter) THEN
        RAISE EXCEPTION 'Trimestre observado posterior ao da divulgação' USING ERRCODE='check_violation';
    END IF;
    RETURN NEW;
END;
$$;
CREATE OR REPLACE TRIGGER check_observed_quarter BEFORE INSERT OR UPDATE OF released_on, observed_quarter
ON bea.gdp FOR EACH ROW EXECUTE FUNCTION bea.check_observed_quarter();
CREATE OR REPLACE TRIGGER check_observed_quarter BEFORE UPDATE OF release_quarter
ON bea.releases FOR EACH ROW EXECUTE FUNCTION bea.check_observed_quarter();
"""


def configure(parser):
    parser.description = "PIB real trimestral dos EUA em 24 divulgações do BEA para 2023 e 2024."


def acquire(args):
    def collect(directory):
        for name, url in FILES.items():
            yield snapshots.download(directory, name, url)

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _quarter_start(label):
    return date(int(label[:4]), 1 + 3 * (int(label[-1]) - 1), 1)


def _series(workbook, sheet, code, release):
    rows = workbook.get_sheet_by_name(sheet).to_python(nrows=9)
    if len(rows) != 9:
        raise ValueError(f"Planilha NIPA incompleta: {release.published} {sheet}.")
    title, unit, period, provider, published, _, _, header, gdp = rows
    expected_table = "1.1.6" if sheet == LEVEL_SHEET else "1.1.1"
    if (not title[0].startswith(f"Table {expected_table}.") or provider[0] != "Bureau of Economic Analysis"
            or not period[0].endswith(f" to {release.quarter}") or not published[0].startswith("Data published ")
            or header[0] != "Line" or gdp[0] != "1" or gdp[2] != code
            or datetime.strptime(published[0].removeprefix("Data published "), "%B %d, %Y").date().isoformat()
            != release.published):
        raise ValueError(f"Identificação divergente: {release.published} {sheet}.")
    selected = [(key, value) for key, value in zip(header, gdp, strict=True) if key in QUARTERS]
    if [key for key, _ in selected] != list(QUARTERS[:QUARTERS.index(release.quarter) + 1]):
        raise ValueError(f"Cobertura trimestral divergente: {release.published} {sheet}.")
    if any(not isinstance(value, (int, float)) for _, value in selected):
        raise ValueError(f"Valor ausente ou inválido: {release.published} {sheet}.")
    return unit[0], {key: Decimal(str(value)) for key, value in selected}


def _read(snapshot):
    from python_calamine import CalamineWorkbook

    if snapshot.parameters != PARAMETERS or {file["name"]: file["url"] for file in snapshot.files} != FILES:
        raise ValueError("Parâmetros ou procedência divergentes do recorte BEA.")
    releases, observations = [], []
    for release in RELEASES:
        with CalamineWorkbook.from_path(snapshot.directory / f"{release.published}-archive.xlsx") as workbook:
            level_unit, levels = _series(workbook, LEVEL_SHEET, "A191RX", release)
            rate_unit, rates = _series(workbook, RATE_SHEET, "A191RL", release)
        unit = re.fullmatch(rf"\[Millions of chained \((2012|2017)\) dollars\] {SAAR}", level_unit)
        expected_year = 2012 if release.published < "2023-09-28" else 2017
        if not unit or int(unit[1]) != expected_year or rate_unit != f"[Percent] {SAAR}":
            raise ValueError(f"Unidade divergente: {release.published}.")
        releases.append((release.published, _quarter_start(release.quarter), release.estimate,
                         METHOD_UPDATES.get(release.published), expected_year, release.announcement_url))
        for quarter, level in levels.items():
            rate = rates[quarter]
            if not (level.is_finite() and level > 0 and level == level.to_integral_value()
                    and rate.is_finite() and rate == rate.quantize(Decimal("0.1"))):
                raise ValueError(f"Precisão ou valor divergente: {release.published} {quarter}.")
            observations.append((release.published, _quarter_start(quarter), int(level), rate))
    tables = {"releases": (RELEASE_COLUMNS, releases), "gdp": (GDP_COLUMNS, observations)}
    statistics = dict(releases=len(releases), quarters=len(QUARTERS), observations=len(observations),
                      raw_bytes=sum(file["bytes"] for file in snapshot.files))
    return tables, statistics


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    tables, statistics = _read(snapshot)
    return postgres.publish_tables(SOURCE, STRUCTURE, tables, snapshot, statistics)


def validate():
    manifest = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True)
    tables, statistics = _read(snapshot)
    if manifest != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("Manifesto PostgreSQL divergente do snapshot BEA.")
    postgres.verify_tables(SOURCE, tables)
    return dict(snapshot_id=snapshot.id, **statistics)
