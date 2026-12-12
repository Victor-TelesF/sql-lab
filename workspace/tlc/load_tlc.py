"""Materialise the published NYC TLC snapshot into a DuckDB file and a PostgreSQL schema.

Run from the repo root:  uv run python -I workspace/tlc/load_tlc.py
Reads the snapshot pointed to by data/tlc/current. Refuses to overwrite existing targets.
"""
import json, os, sys, tempfile, time
from pathlib import Path

import duckdb, psycopg

ROOT = Path(__file__).resolve().parents[2]
snap_id = (ROOT / "data/tlc/current").read_text().strip()
snap = ROOT / "data/tlc/snapshots" / snap_id
manifest = json.loads((snap / "manifest.json").read_text())
months = [f for f in manifest["files"] if "month" in f]
env = dict(l.split("=", 1) for l in (ROOT / ".env").read_text().split() if "=" in l)

COLS = [  # name, duckdb type, postgres type
    ("vendorid", "INTEGER", "integer"), ("tpep_pickup_datetime", "TIMESTAMP", "timestamp"),
    ("tpep_dropoff_datetime", "TIMESTAMP", "timestamp"), ("passenger_count", "BIGINT", "bigint"),
    ("trip_distance", "DOUBLE", "double precision"), ("ratecodeid", "BIGINT", "bigint"),
    ("store_and_fwd_flag", "VARCHAR", "text"), ("pulocationid", "INTEGER", "integer"),
    ("dolocationid", "INTEGER", "integer"), ("payment_type", "BIGINT", "bigint"),
    ("fare_amount", "DOUBLE", "double precision"), ("extra", "DOUBLE", "double precision"),
    ("mta_tax", "DOUBLE", "double precision"), ("tip_amount", "DOUBLE", "double precision"),
    ("tolls_amount", "DOUBLE", "double precision"), ("improvement_surcharge", "DOUBLE", "double precision"),
    ("total_amount", "DOUBLE", "double precision"), ("congestion_surcharge", "DOUBLE", "double precision"),
    ("airport_fee", "DOUBLE", "double precision"), ("source_month", "VARCHAR", "text"),
]
SRC = ("VendorID, tpep_pickup_datetime, tpep_dropoff_datetime, passenger_count, trip_distance, RatecodeID, "
       "store_and_fwd_flag, PULocationID, DOLocationID, payment_type, fare_amount, extra, mta_tax, tip_amount, "
       "tolls_amount, improvement_surcharge, total_amount, congestion_surcharge, Airport_fee")
names = ", ".join(c[0] for c in COLS)

def select(path, month):
    return f"SELECT {SRC}, '{month}' AS source_month FROM read_parquet('{path}')"

# ---- DuckDB ----
dpath = ROOT / "data/tlc/duckdb" / f"tlc_{snap_id[:12]}.duckdb"
dpath.parent.mkdir(exist_ok=True)
if dpath.exists():
    sys.exit(f"já existe: {dpath}")
t0 = time.time()
d = duckdb.connect(str(dpath))
d.execute("CREATE TABLE yellow_trips (" + ", ".join(f"{n} {t}" for n, t, _ in COLS) + ")")
for f in months:
    d.execute(f"INSERT INTO yellow_trips {select(snap / f['name'], f'2024-{f['month']:02}')}")
d.execute(f"CREATE TABLE taxi_zones AS SELECT LocationID::INTEGER AS locationid, Borough AS borough, Zone AS zone, service_zone FROM read_csv('{snap / 'taxi_zone_lookup.csv'}', header=true)")
d.execute("CREATE TABLE dataset AS SELECT ? AS snapshot_id, ? AS manifest", [snap_id, json.dumps(manifest)])
print(f"DuckDB pronto em {time.time()-t0:.0f}s", flush=True)

# ---- PostgreSQL (one transaction) ----
url = f"host=127.0.0.1 port={env['POSTGRES_PORT']} dbname={env['POSTGRES_DB']} user={env['POSTGRES_USER']} password={env['POSTGRES_PASSWORD']}"
with psycopg.connect(url) as pg, tempfile.TemporaryDirectory() as tmp:
    cur = pg.cursor()
    cur.execute("CREATE SCHEMA tlc")  # falha se já existir
    cur.execute("CREATE TABLE tlc.yellow_trips (" + ", ".join(f"{n} {t}" for n, _, t in COLS) + ")")
    cur.execute("CREATE TABLE tlc.taxi_zones (locationid integer PRIMARY KEY, borough text, zone text, service_zone text)")
    cur.execute("CREATE TABLE tlc.dataset (snapshot_id text NOT NULL, manifest jsonb NOT NULL)")
    for f in months:
        csv = Path(tmp) / "m.csv"
        d.execute(f"COPY (SELECT {names} FROM yellow_trips WHERE source_month='2024-{f['month']:02}') TO '{csv}' (FORMAT csv, HEADER false, NULL '')")
        with cur.copy(f"COPY tlc.yellow_trips ({names}) FROM STDIN (FORMAT csv, NULL '')") as cp:
            with open(csv, "rb") as fh:
                while chunk := fh.read(1 << 20):
                    cp.write(chunk)
        csv.unlink()
        print(f"  pg mês {f['month']:02} ok ({time.time()-t0:.0f}s)", flush=True)
    zcsv = Path(tmp) / "z.csv"
    d.execute(f"COPY taxi_zones TO '{zcsv}' (FORMAT csv, HEADER false, NULL '')")
    with cur.copy("COPY tlc.taxi_zones FROM STDIN (FORMAT csv, NULL '')") as cp:
        cp.write(zcsv.read_bytes())
    cur.execute("INSERT INTO tlc.dataset VALUES (%s, %s::jsonb)", [snap_id, json.dumps(manifest)])
    pg.commit()
    pg.autocommit = True
    cur.execute("ANALYZE tlc.yellow_trips"); cur.execute("ANALYZE tlc.taxi_zones")
print(f"concluído em {time.time()-t0:.0f}s")
