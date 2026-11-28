"""EIA-930 historical balance and interchange for the 2024 reporting year."""

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date
import json
from tempfile import TemporaryFile

import lab

from . import postgres, snapshots


SOURCE = "eia930"
YEAR = 2024
BASE = "https://www.eia.gov/electricity/gridmonitor/sixMonthFiles"
PRODUCTS = ("balance", "interchange")
SEMESTERS = {1: "Jan_Jun", 2: "Jul_Dec"}
COMMON = {
    "Balancing Authority": "ba_code",
    "Data Date": "operating_date",
    "Hour Number": "hour_number",
    "Local Time at End of Hour": "local_hour_end",
    "UTC Time at End of Hour": "utc_hour_end",
    "Region": "region_code",
}
BALANCE = {
    "Demand Forecast (MW)": "demand_forecast_mw",
    "Demand (MW)": "demand_mw",
    "Net Generation (MW)": "net_generation_mw",
    "Total Interchange (MW)": "total_interchange_mw",
    "Sum(Valid DIBAs) (MW)": "valid_interchange_sum_mw",
    "Demand (MW) (Imputed)": "demand_imputed_mw",
    "Net Generation (MW) (Imputed)": "net_generation_imputed_mw",
    "Total Interchange (MW) (Imputed)": "total_interchange_imputed_mw",
    "Demand (MW) (Adjusted)": "demand_adjusted_mw",
    "Net Generation (MW) (Adjusted)": "net_generation_adjusted_mw",
    "Total Interchange (MW) (Adjusted)": "total_interchange_adjusted_mw",
}
INTERCHANGE = {
    "Directly Interconnected Balancing Authority": "neighbor_ba_code",
    "Interchange (MW)": "interchange_mw",
    "DIBA_Region": "neighbor_region_code",
}
FUELS = {
    "Coal": "coal",
    "Natural Gas": "natural_gas",
    "Nuclear": "nuclear",
    "All Petroleum Products": "petroleum",
    "Other Fuel Sources": "other_fuel",
    "Unknown Fuel Sources": "unknown_fuel",
}
SEMESTER_FUELS = {
    1: {
        "Hydropower and Pumped Storage": "hydro_and_pumped_storage",
        "Solar": "solar",
        "Wind": "wind",
    },
    2: {
        "Hydropower Excluding Pumped Storage": "hydro_excluding_pumped_storage",
        "Pumped Storage": "pumped_storage",
        "Solar without Integrated Battery Storage": "solar_without_storage",
        "Solar with Integrated Battery Storage": "solar_with_storage",
        "Wind without Integrated Battery Storage": "wind_without_storage",
        "Wind with Integrated Battery Storage": "wind_with_storage",
        "Battery Storage": "battery_storage",
        "Other Energy Storage": "other_energy_storage",
        "Unknown Energy Storage": "unknown_energy_storage",
        "Geothermal": "geothermal",
    },
}
HEADER_ALIASES = {
    "Net Generation (MW) from Pumped Storage  (Adjusted)": "Net Generation (MW) from Pumped Storage (Adjusted)",
    "Net Generation (MW) from Solar witho Integrated Battery Storage (Adjusted)":
        "Net Generation (MW) from Solar with Integrated Battery Storage (Adjusted)",
}
KEYS = {
    "balance": "ba_code, utc_hour_end",
    "interchange": "ba_code, utc_hour_end, neighbor_ba_code",
}


def _generation_fields(semester):
    fuels = FUELS | SEMESTER_FUELS[semester]
    return {
        f"Net Generation (MW) from {fuel}{label}": f"{column}{suffix}_mw"
        for label, suffix in (("", ""), (" (Imputed)", "_imputed"), (" (Adjusted)", "_adjusted"))
        for fuel, column in fuels.items()
    }


def _columns(header, product, semester):
    fields = COMMON | INTERCHANGE
    if product == "balance":
        fields = COMMON | BALANCE | _generation_fields(semester)
        header = [HEADER_ALIASES.get(field, field) for field in header]
    if len(header) != len(fields) or set(header) != fields.keys():
        raise ValueError(f"Cabeçalho inesperado em {_filename(product, semester)}.")
    return ", ".join(fields[field] for field in header)


def _structure():
    common_columns = """
        ba_code text NOT NULL CHECK (ba_code <> ''),
        operating_date date NOT NULL,
        hour_number smallint NOT NULL CHECK (hour_number BETWEEN 1 AND 25),
        local_hour_end timestamp NOT NULL,
        utc_hour_end timestamptz NOT NULL,
        region_code text NOT NULL CHECK (region_code <> ''),
        CHECK (local_hour_end >= operating_date AND local_hour_end <= operating_date + 1),
        CHECK (local_hour_end = date_trunc('hour', local_hour_end)),
        CHECK (utc_hour_end = date_trunc('hour', utc_hour_end, 'UTC'))
    """
    measures = BALANCE | _generation_fields(1) | _generation_fields(2)
    balance_columns = ",\n".join(f"{column} integer" for column in measures.values())
    return f"""
CREATE SCHEMA IF NOT EXISTS {SOURCE};
CREATE TABLE IF NOT EXISTS {SOURCE}.balance (
    {common_columns},
    {balance_columns},
    PRIMARY KEY ({KEYS['balance']})
);
CREATE TABLE IF NOT EXISTS {SOURCE}.interchange (
    {common_columns},
    neighbor_ba_code text NOT NULL CHECK (neighbor_ba_code <> ''),
    interchange_mw integer,
    neighbor_region_code text,
    PRIMARY KEY ({KEYS['interchange']})
);
CREATE INDEX IF NOT EXISTS eia930_balance_hour_idx ON {SOURCE}.balance (utc_hour_end);
CREATE INDEX IF NOT EXISTS eia930_interchange_hour_idx ON {SOURCE}.interchange (utc_hour_end);
CREATE TABLE IF NOT EXISTS {SOURCE}.dataset (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    snapshot_id text NOT NULL,
    manifest jsonb NOT NULL,
    published_at timestamptz NOT NULL DEFAULT now()
);
"""


def configure(parser):
    parser.add_argument("--semester", type=int, choices=SEMESTERS,
                        help="Adquirir apenas um semestre. O padrão é o ano de 2024 completo.")


def _filename(product, semester):
    return f"EIA930_{product.upper()}_{YEAR}_{SEMESTERS[semester]}.csv"


def acquire(args):
    semesters = [args.semester] if args.semester else list(SEMESTERS)
    parameters = dict(year=YEAR, semesters=semesters)

    def collect(directory):
        def download(partition):
            product, semester = partition
            name = _filename(product, semester)
            return snapshots.download(directory, name, f"{BASE}/{name}", product=product, semester=semester)

        partitions = [(product, semester) for product in PRODUCTS for semester in semesters]
        with ThreadPoolExecutor(max_workers=len(partitions)) as pool:
            return list(pool.map(download, partitions))

    return snapshots.acquire(SOURCE, parameters, collect)


def _partitions(snapshot):
    semesters = snapshot.parameters["semesters"]
    if snapshot.parameters != dict(year=YEAR, semesters=semesters) or semesters not in ([1], [2], [1, 2]):
        raise ValueError("Recorte EIA-930 inválido.")
    files = {file["name"]: file for file in snapshot.files}
    expected = {_filename(product, semester) for product in PRODUCTS for semester in semesters}
    if files.keys() != expected:
        raise ValueError("O manifesto EIA-930 deve incluir os dois produtos de cada semestre selecionado.")
    for product in PRODUCTS:
        for semester in semesters:
            name = _filename(product, semester)
            file = files[name]
            if (file["url"], file["product"], file["semester"]) != (f"{BASE}/{name}", product, semester):
                raise ValueError(f"Procedência divergente no manifesto: {name}.")
            yield product, semester, snapshot.directory / name


def _copy_partition(script, product, semester, path):
    start = date(YEAR, 1, 1) if semester == 1 else date(YEAR, 7, 1)
    end = date(YEAR, 7, 1) if semester == 1 else date(YEAR + 1, 1, 1)
    table = f"incoming_{product}"
    with path.open("rb") as source:
        header_line = source.readline()
        line_ending = b"\r\n" if header_line.endswith(b"\r\n") else b"\n"
        header = next(csv.reader([header_line.decode("utf-8-sig")]))
        columns = _columns(header, product, semester)
        script.write(f"""
ALTER TABLE {table} ADD CONSTRAINT source_period
    CHECK (operating_date >= DATE '{start}' AND operating_date < DATE '{end}') NOT VALID;
COPY {table} ({columns}) FROM STDIN WITH (FORMAT csv);
""".encode())
        line = header_line
        for line in source:
            if line.rstrip(b"\r\n") == rb"\.":
                raise ValueError(f"Marcador COPY inesperado em {path.name}.")
            script.write(line)
        if not line.endswith(b"\n"):
            script.write(line_ending)
        script.write(rb"\." + line_ending)
    script.write(f"""ALTER TABLE {table} DROP CONSTRAINT source_period;
DO $$ BEGIN
    IF (SELECT count(DISTINCT operating_date) FROM {table}
        WHERE operating_date >= DATE '{start}' AND operating_date < DATE '{end}') <> {(end - start).days}
    THEN RAISE EXCEPTION 'Dias de operação ausentes no arquivo {path.name}';
    END IF;
END $$;
""".encode())


def _candidate_manifest(snapshot):
    metadata = lab.quote(json.dumps(snapshot.manifest, ensure_ascii=False))
    return f"""
CREATE TEMP TABLE incoming_dataset ON COMMIT DROP AS
WITH balance AS (
    SELECT count(*) AS balance_rows, count(DISTINCT ba_code) AS reporting_authorities,
        min(utc_hour_end) AS first_utc_hour_end, max(utc_hour_end) AS last_utc_hour_end,
        count(*) - count(demand_mw) AS missing_reported_demand,
        count(*) - count(demand_forecast_mw) AS missing_demand_forecast
    FROM incoming_balance
), interchange AS (
    SELECT count(*) AS interchange_rows, count(DISTINCT (ba_code, neighbor_ba_code)) AS directed_pairs,
        count(*) - count(interchange_mw) AS missing_reported_interchange
    FROM incoming_interchange
)
SELECT {lab.quote(snapshot.id)}::text AS snapshot_id,
    {metadata}::jsonb || jsonb_build_object('statistics', to_jsonb(balance) || to_jsonb(interchange)) AS manifest
FROM balance, interchange;
"""


def _verify():
    checks = [
        f"""
    IF EXISTS (
        SELECT FROM incoming_{table} AS i
        FULL JOIN {SOURCE}.{table} AS p USING ({key})
        WHERE ROW(i.*) IS DISTINCT FROM ROW(p.*)
    ) THEN RAISE EXCEPTION 'Tabela {table} diverge do snapshot';
    END IF;
"""
        for table, key in KEYS.items()
    ]
    return f"""
DO $$ BEGIN
    IF NOT EXISTS (
        SELECT FROM incoming_dataset i JOIN {SOURCE}.dataset p USING (snapshot_id)
        WHERE p.manifest = i.manifest
    ) THEN RAISE EXCEPTION 'Manifesto publicado diverge do snapshot';
    END IF;
    {"".join(checks)}
END $$;
"""


def _publish():
    return rf"""
SELECT NOT EXISTS (
    SELECT FROM incoming_dataset i JOIN {SOURCE}.dataset p USING (snapshot_id)
) AS changed \gset
\if :changed
TRUNCATE {SOURCE}.balance, {SOURCE}.interchange;
INSERT INTO {SOURCE}.balance SELECT * FROM incoming_balance;
INSERT INTO {SOURCE}.interchange SELECT * FROM incoming_interchange;
INSERT INTO {SOURCE}.dataset (snapshot_id, manifest)
SELECT snapshot_id, manifest FROM incoming_dataset
ON CONFLICT (singleton) DO UPDATE
SET snapshot_id=excluded.snapshot_id, manifest=excluded.manifest, published_at=now();
ANALYZE {SOURCE}.balance;
ANALYZE {SOURCE}.interchange;
\else
{_verify()}
\endif
"""


def _load(snapshot, *, publish):
    with TemporaryFile() as script:
        start = "BEGIN;" if publish else "BEGIN ISOLATION LEVEL REPEATABLE READ;"
        script.write(f"{start}\nSET LOCAL DateStyle = 'ISO, MDY';\nSET LOCAL TIME ZONE 'UTC';\n".encode())
        if publish:
            script.write(f"SELECT pg_advisory_xact_lock(hashtextextended('sql-lab:{SOURCE}', 0));\n".encode())
            script.write(_structure().encode())
        for table in PRODUCTS:
            script.write(f"""
CREATE TEMP TABLE incoming_{table} (LIKE {SOURCE}.{table} INCLUDING ALL) ON COMMIT DROP;
""".encode())
        for product, semester, path in _partitions(snapshot):
            _copy_partition(script, product, semester, path)
        script.write(_candidate_manifest(snapshot).encode())
        script.write((_publish() if publish else _verify()).encode())
        end = "COMMIT;" if publish else "ROLLBACK;"
        script.write(f"""
SELECT jsonb_build_object('snapshot_id', snapshot_id) || (manifest -> 'statistics') FROM incoming_dataset;
{end}
""".encode())
        script.seek(0)
        result = lab.compose(*lab.psql_args(), stdin=script, capture_output=True, text=True, encoding="utf-8")
    return json.loads(result.stdout)


def prepare(snapshot_id):
    return _load(snapshots.read_snapshot(SOURCE, snapshot_id, verify=True), publish=True)


def validate():
    manifest = postgres.published(SOURCE)
    return _load(snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True), publish=False)
