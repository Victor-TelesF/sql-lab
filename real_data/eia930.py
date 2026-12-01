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


HOUR_KEY = KEYS["balance"]
REGISTRY = {
    "authorities": "ba_code",
    "balance": HOUR_KEY,
    "interchange": KEYS["interchange"],
    "generation": f"{HOUR_KEY}, fuel_code",
}
HOUR_COLUMNS = """
    operating_date date NOT NULL,
    hour_number smallint NOT NULL CHECK (hour_number BETWEEN 1 AND 25),
    local_hour_end timestamp NOT NULL,
    utc_hour_end timestamptz NOT NULL
"""
HOUR_CHECKS = """
    CHECK (local_hour_end BETWEEN operating_date AND operating_date + 1),
    CHECK (local_hour_end = date_trunc('hour', local_hour_end)),
    CHECK (utc_hour_end = date_trunc('hour', utc_hour_end, 'UTC'))
"""
BALANCE_COLUMNS = ",\n".join(f"{column} integer" for column in BALANCE.values())
REGION_COLUMN = "region_code text NOT NULL CHECK (region_code <> '')"
FUEL_CODES = FUELS | SEMESTER_FUELS[1] | SEMESTER_FUELS[2]


def _staging():
    # Each CSV is typed using its original layout before resolving dependencies.
    generation = _generation_fields(1) | _generation_fields(2)
    generation_columns = ",\n".join(f"{column} integer" for column in generation.values())
    common = f"ba_code text NOT NULL CHECK (ba_code <> ''), {HOUR_COLUMNS}, {REGION_COLUMN}"
    return f"""
CREATE TEMP TABLE raw_balance (
    {common}, {BALANCE_COLUMNS}, {generation_columns},
    PRIMARY KEY ({HOUR_KEY}), {HOUR_CHECKS}
) ON COMMIT DROP;
CREATE TEMP TABLE raw_interchange (
    {common},
    neighbor_ba_code text NOT NULL CHECK (neighbor_ba_code <> ''),
    interchange_mw integer,
    neighbor_region_code text,
    PRIMARY KEY ({KEYS['interchange']}), {HOUR_CHECKS}
) ON COMMIT DROP;
"""


def _structure():
    fuel_codes = ", ".join(map(lab.quote, FUEL_CODES.values()))
    return f"""
CREATE TABLE IF NOT EXISTS {SOURCE}.authorities (
    ba_code text PRIMARY KEY CHECK (ba_code <> ''),
    region_code text CHECK (region_code <> '')
);
CREATE TABLE IF NOT EXISTS {SOURCE}.balance (
    ba_code text NOT NULL REFERENCES {SOURCE}.authorities,
    {HOUR_COLUMNS}, {BALANCE_COLUMNS},
    PRIMARY KEY ({HOUR_KEY}), {HOUR_CHECKS}
);
CREATE TABLE IF NOT EXISTS {SOURCE}.interchange (
    ba_code text NOT NULL,
    utc_hour_end timestamptz NOT NULL,
    neighbor_ba_code text NOT NULL REFERENCES {SOURCE}.authorities,
    interchange_mw integer,
    PRIMARY KEY ({KEYS['interchange']}),
    FOREIGN KEY ({HOUR_KEY}) REFERENCES {SOURCE}.balance
);
CREATE TABLE IF NOT EXISTS {SOURCE}.generation (
    ba_code text NOT NULL,
    utc_hour_end timestamptz NOT NULL,
    fuel_code text NOT NULL CHECK (fuel_code IN ({fuel_codes})),
    reported_mw integer,
    imputed_mw integer,
    adjusted_mw integer,
    PRIMARY KEY ({REGISTRY['generation']}),
    FOREIGN KEY ({HOUR_KEY}) REFERENCES {SOURCE}.balance
);
CREATE INDEX IF NOT EXISTS eia930_balance_hour_idx ON {SOURCE}.balance (utc_hour_end);
CREATE INDEX IF NOT EXISTS eia930_interchange_hour_idx ON {SOURCE}.interchange (utc_hour_end);
"""


PUBLICATION = f"""
CREATE SCHEMA IF NOT EXISTS {SOURCE};
CREATE TABLE IF NOT EXISTS {SOURCE}.dataset (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    snapshot_id text NOT NULL,
    manifest jsonb NOT NULL,
    published_at timestamptz NOT NULL DEFAULT now()
);
"""


def _normalize():
    rows = []
    for semester in SEMESTERS:
        for fuel in (FUELS | SEMESTER_FUELS[semester]).values():
            rows.append(f"({semester}, '{fuel}', {fuel}_mw, {fuel}_imputed_mw, {fuel}_adjusted_mw)")
    fuel_rows = ",\n        ".join(rows)
    totals = ", ".join(BALANCE.values())
    return f"""
DO $$ BEGIN
    IF EXISTS (
        SELECT FROM raw_interchange i LEFT JOIN raw_balance b USING ({HOUR_KEY})
        WHERE b.ba_code IS NULL OR (i.operating_date, i.hour_number, i.local_hour_end, i.region_code)
                IS DISTINCT FROM (b.operating_date, b.hour_number, b.local_hour_end, b.region_code)
    ) THEN RAISE EXCEPTION 'Hora ou região informante divergente entre os produtos EIA-930';
    END IF;
END $$;
CREATE TEMP TABLE incoming_authorities ON COMMIT DROP AS
SELECT ba_code, region_code FROM raw_balance
UNION
SELECT neighbor_ba_code, neighbor_region_code FROM raw_interchange;
ALTER TABLE incoming_authorities ADD PRIMARY KEY (ba_code);
CREATE TEMP TABLE incoming_balance ON COMMIT DROP AS
SELECT ba_code, operating_date, hour_number, local_hour_end, utc_hour_end, {totals} FROM raw_balance;
CREATE TEMP TABLE incoming_interchange ON COMMIT DROP AS
SELECT ba_code, utc_hour_end, neighbor_ba_code, interchange_mw FROM raw_interchange;
CREATE TEMP TABLE incoming_generation ON COMMIT DROP AS
SELECT b.ba_code, b.utc_hour_end, f.fuel_code, f.reported_mw, f.imputed_mw, f.adjusted_mw
FROM raw_balance b
CROSS JOIN LATERAL (VALUES
        {fuel_rows}
) AS f(semester, fuel_code, reported_mw, imputed_mw, adjusted_mw)
WHERE f.semester = CASE WHEN b.operating_date < DATE '{YEAR}-07-01' THEN 1 ELSE 2 END;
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
    table = f"raw_{product}"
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
    FROM raw_balance
), interchange AS (
    SELECT count(*) AS interchange_rows, count(DISTINCT (ba_code, neighbor_ba_code)) AS directed_pairs,
        count(*) - count(interchange_mw) AS missing_reported_interchange
    FROM raw_interchange
)
SELECT {lab.quote(snapshot.id)}::text AS snapshot_id,
    {metadata}::jsonb || jsonb_build_object('statistics', to_jsonb(balance) || to_jsonb(interchange)) AS manifest
FROM balance, interchange;
"""


def _verify_tables(tables, prefix):
    checks = [
        f"""
    IF EXISTS (
        SELECT FROM {prefix}_{table} AS i
        FULL JOIN {SOURCE}.{table} AS p USING ({key})
        WHERE ROW(i.*) IS DISTINCT FROM ROW(p.*)
    ) THEN RAISE EXCEPTION 'Tabela {table} diverge do snapshot';
    END IF;
"""
        for table, key in tables.items()
    ]
    return f"DO $$ BEGIN {''.join(checks)} END $$;"


def _verify_manifest():
    return f"""
DO $$ BEGIN
    IF NOT EXISTS (
        SELECT FROM incoming_dataset i JOIN {SOURCE}.dataset p USING (snapshot_id)
        WHERE p.manifest = i.manifest
    ) THEN RAISE EXCEPTION 'Manifesto publicado diverge do snapshot';
    END IF;
END $$;
"""


def _publish():
    tables = ", ".join(f"{SOURCE}.{table}" for table in REGISTRY)
    insert = "\n".join(f"INSERT INTO {SOURCE}.{table} SELECT * FROM incoming_{table};" for table in REGISTRY)
    analyze = "\n".join(f"ANALYZE {SOURCE}.{table};" for table in REGISTRY)
    return rf"""
SELECT NOT EXISTS (
    SELECT FROM incoming_dataset i JOIN {SOURCE}.dataset p USING (snapshot_id)
) AS changed,
EXISTS (
    SELECT FROM pg_attribute
    WHERE attrelid=to_regclass('{SOURCE}.balance') AND attname='coal_mw' AND NOT attisdropped
) AS legacy \gset
\if :legacy
\if :changed
\else
{_verify_manifest()}
{_verify_tables(KEYS, "raw")}
\endif
DROP TABLE {SOURCE}.balance, {SOURCE}.interchange;
\endif
{_structure()}
SELECT :'changed'::boolean OR :'legacy'::boolean AS write_data \gset
\if :write_data
TRUNCATE {tables};
{insert}
{analyze}
\else
{_verify_manifest()}
{_verify_tables(REGISTRY, "incoming")}
\endif
\if :changed
INSERT INTO {SOURCE}.dataset (snapshot_id, manifest)
SELECT snapshot_id, manifest FROM incoming_dataset
ON CONFLICT (singleton) DO UPDATE
SET snapshot_id=excluded.snapshot_id, manifest=excluded.manifest, published_at=now();
\endif
"""


def _load(snapshot, *, publish):
    with TemporaryFile() as script:
        start = "BEGIN;" if publish else "BEGIN ISOLATION LEVEL REPEATABLE READ;"
        script.write(f"{start}\nSET LOCAL DateStyle = 'ISO, MDY';\nSET LOCAL TIME ZONE 'UTC';\n".encode())
        if publish:
            script.write(f"SELECT pg_advisory_xact_lock(hashtextextended('sql-lab:{SOURCE}', 0));\n".encode())
            script.write(PUBLICATION.encode())
            script.write(postgres.skip_existing_publication(SOURCE).encode())
            script.write(rf"""
\if :skip_publication
SELECT jsonb_build_object('snapshot_id', snapshot_id) || (manifest -> 'statistics')
FROM {SOURCE}.dataset WHERE singleton;
\quit
\endif
""".encode())
        script.write(_staging().encode())
        for product, semester, path in _partitions(snapshot):
            _copy_partition(script, product, semester, path)
        script.write(_normalize().encode())
        script.write(_candidate_manifest(snapshot).encode())
        script.write((_publish() if publish else _verify_manifest() + _verify_tables(REGISTRY, "incoming")).encode())
        end = "COMMIT;" if publish else "ROLLBACK;"
        script.write(f"""
SELECT jsonb_build_object('snapshot_id', snapshot_id) || (manifest -> 'statistics') FROM incoming_dataset;
{end}
""".encode())
        script.seek(0)
        result = lab.psql(stdin=script, capture=True)
    return json.loads(result.stdout)


def prepare(snapshot_id):
    return _load(snapshots.read_snapshot(SOURCE, snapshot_id, verify=True), publish=True)


def validate():
    manifest = postgres.published(SOURCE)
    return _load(snapshots.read_snapshot(SOURCE, manifest["snapshot_id"], verify=True), publish=False)
