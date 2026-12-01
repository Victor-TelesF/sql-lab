"""Opt-in PostgreSQL integration checks. Each project owns a disposable volume."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile
from threading import Event
from time import monotonic, sleep
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lab


@contextmanager
def database():
    project = "sql-lab-test-" + uuid.uuid4().hex[:12]
    with patch.dict(os.environ, COMPOSE_PROJECT_NAME=project, POSTGRES_PORT="0",
                    POSTGRES_USER="lab", POSTGRES_PASSWORD="integration_local_only", POSTGRES_DB="sql_lab"):
        try:
            yield
        finally:
            lab.compose("--project-name", project, "down", "--volumes")


def run(*args, succeeds=True):
    result = subprocess.run([sys.executable, "lab.py", *args], cwd=ROOT, text=True, capture_output=True, timeout=300)
    if (result.returncode == 0) != succeeds:
        raise AssertionError(f"Unexpected exit for {args}: {result.stdout}\n{result.stderr}")
    return result


def query(sql):
    return lab.psql(sql, capture=True).stdout.strip()


def facts(domain):
    # Only used with small. One checksum per table, independent of metadata.
    return table_facts(domain, lab.DOMAINS[domain].TABLES)


def table_facts(domain, tables):
    return dict(line.split("|") for line in query("\n".join(
        f"SELECT '{table}', md5(string_agg(t::text, E'\\n' ORDER BY t::text)) FROM {domain}.{table} t;"
        for table in tables
    )).splitlines())


def metadata(domain):
    return query(f"SELECT manifest, loaded_at FROM lab.dataset WHERE domain='{domain}';")


def check_concurrent_loads():
    # Both sessions request the same empty domain. Hold the first at the start
    # of COPY until PostgreSQL confirms that the second is waiting on its lock.
    run("migrate", "--domain", "commerce")
    entered, release = Event(), Event()
    original = lab.write_domain

    def pause(*args):
        entered.set()
        if not release.wait(30):
            raise AssertionError("Timed out waiting for the competing seed")
        original(*args)

    with patch.object(lab, "write_domain", side_effect=pause) as generate, ThreadPoolExecutor(2) as pool:
        first = pool.submit(lab.seed_data, ["commerce"], "small", 2026)
        try:
            assert entered.wait(20)
            second = pool.submit(lab.seed_data, ["commerce"], "small", 2026)
            deadline = monotonic() + 15
            while query(f"SELECT EXISTS (SELECT FROM pg_locks WHERE locktype='advisory' AND objid={lab.LOCK} AND NOT granted);") != "t":
                if monotonic() >= deadline:
                    raise AssertionError("Second seed never waited on the lock")
                sleep(0.1)
        finally:
            release.set()
        first.result()
        second.result()
        assert generate.call_count == 1
    run("validate", "--domain", "commerce")


def check_legacy_upgrade():
    run("up", "--domain", "commerce")
    initial = lab.ROOT / "domains/telemetry/migrations/001_initial.sql"
    with patch.object(lab, "migrations", return_value=[initial]):
        lab.migrate(["telemetry"])
    query("""INSERT INTO telemetry.sensors
             SELECT 'S' || lpad(i::text, 4, '0'), 'Site-1', '2023-12-02', 15, 30
             FROM generate_series(1,12) i;
             INSERT INTO telemetry.readings_raw VALUES
             (1,'first','S0001','2024-01-01','2024-01-01 00:02+00',NULL,40),
             (2,'first','S0001','2024-01-01','2024-01-01 00:05+00',NULL,40),
             (3,'second','UNKNOWN','2024-01-01','2024-01-01 00:08+00',999,120);""")
    legacy_raw = ("SELECT md5(string_agg(row(ingestion_id, source_event_id, sensor_code, observed_at, "
                  "received_at, temperature_c, battery_pct)::text, E'\\n' ORDER BY ingestion_id)) FROM telemetry.readings_raw;")
    before_raw = query(legacy_raw)
    before_sensors = table_facts("telemetry", ["sensors"])
    before_commerce = facts("commerce")
    query("DELETE FROM lab.migrations WHERE name='migrations/001_domain_dataset.sql';")
    old_migrations = "SELECT name, checksum, applied_at FROM lab.migrations WHERE name LIKE 'domains/%/001_initial.sql' ORDER BY name;"
    migrations = query(old_migrations)
    query("CREATE INDEX study_readings_idx ON telemetry.readings_raw(observed_at);")
    index = query("SELECT 'telemetry.study_readings_idx'::regclass::oid;")
    old = {"version": 1, "scale": "small", "seed": 2026,
           "dimensions": {"customers": 300, "orders": 1200, "sensors": 12, "slots": 800},
           "generator_sha256": "578b5fae015a3ad089b98f8c91f4a55c091252f8b5101eafe40b4ce5ed5f517b"}
    query("""DROP TABLE lab.dataset;
        CREATE TABLE lab.dataset (id integer PRIMARY KEY CHECK (id=1), manifest jsonb NOT NULL,
                                  loaded_at timestamptz NOT NULL DEFAULT now());
        INSERT INTO lab.dataset VALUES (1, '{}', '2025-01-02 03:04:05+00');""")
    assert "manifesto global" in run("status").stdout
    assert "Manifesto legado desconhecido" in run("migrate", succeeds=False).stderr
    assert query("SELECT id, manifest FROM lab.dataset;") == "1|{}"
    query(f"UPDATE lab.dataset SET manifest={lab.quote(json.dumps(old))}::jsonb;")
    run("migrate", "--domain", "commerce")
    run("validate", "--domain", "commerce")
    run("validate", "--domain", "telemetry")  # v2 remains valid before its own migration.
    run("migrate", "--domain", "telemetry")
    assert facts("commerce") == before_commerce
    assert query(legacy_raw) == before_raw and table_facts("telemetry", ["sensors"]) == before_sensors
    assert query("SELECT count(*) FROM telemetry.readings_raw WHERE batch_id IS NOT NULL;") == "0"
    fingerprints = {
        "commerce": "3a7e7fc298323ae0a101dc774ca5f1270e3c2fbc685a1b7f0e5102213c9c12d6",
        "telemetry": "eba7700a93de011b590bcb833826af172c61ec89b5c76917e894435780d0b559",
    }
    for domain, fingerprint in fingerprints.items():
        converted = json.loads(query(f"SELECT manifest FROM lab.dataset WHERE domain='{domain}';"))
        expected = lab.manifest(domain, "small", 2026)
        expected.update(version=2, generator_sha256=fingerprint)
        assert converted == expected
    assert query("SELECT bool_and(loaded_at = '2025-01-02 03:04:05+00') FROM lab.dataset;") == "t"
    assert query(old_migrations) == migrations
    assert query("SELECT 'telemetry.study_readings_idx'::regclass::oid;") == index
    run("validate", "--domain", "telemetry")
    assert "Manifesto ausente: finance" in run("validate", succeeds=False).stderr
    earlier = {domain: metadata(domain) for domain in ("commerce", "telemetry")}
    run("up", "--domain", "finance")
    assert {domain: metadata(domain) for domain in earlier} == earlier
    assert facts("commerce") == before_commerce
    assert query(legacy_raw) == before_raw and table_facts("telemetry", ["sensors"]) == before_sensors
    assert "Manifesto ausente: weather" in run("validate", succeeds=False).stderr
    before_weather = {domain: (facts(domain), metadata(domain)) for domain in ("commerce", "telemetry", "finance")}
    run("up", "--domain", "weather")
    assert {domain: (facts(domain), metadata(domain)) for domain in before_weather} == before_weather
    assert "Manifesto ausente: ocean" in run("validate", succeeds=False).stderr
    before_ocean = {domain: (facts(domain), metadata(domain)) for domain in before_weather}
    before_ocean["weather"] = (facts("weather"), metadata("weather"))
    run("up", "--domain", "ocean")
    assert {domain: (facts(domain), metadata(domain)) for domain in before_ocean} == before_ocean
    assert "Manifesto ausente: logistics" in run("validate", succeeds=False).stderr
    run("up", "--domain", "logistics")
    assert "Manifesto ausente: infra" in run("validate", succeeds=False).stderr
    earlier = {d: (facts(d), metadata(d)) for d in lab.DOMAINS if d not in ("infra", "benchmark")}
    run("up", "--domain", "infra")
    assert {d: (facts(d), metadata(d)) for d in earlier} == earlier
    assert "Manifesto ausente: benchmark" in run("validate", succeeds=False).stderr
    earlier["infra"] = (facts("infra"), metadata("infra"))
    run("up", "--domain", "benchmark")
    assert {d: (facts(d), metadata(d)) for d in earlier} == earlier
    run("validate")
    assert "--replace" in run("up", "--domain", "telemetry", succeeds=False).stderr
    commerce_meta = metadata("commerce")
    run("seed", "--domain", "telemetry", "--replace")
    run("validate")
    assert json.loads(metadata("telemetry").split("|")[0])["version"] == 3
    assert metadata("commerce") == commerce_meta and facts("commerce") == before_commerce
    assert query("SELECT 'telemetry.study_readings_idx'::regclass::oid;") == index


def check_migration_rollback():
    migration = query("SELECT name FROM lab.migrations ORDER BY name LIMIT 1;")
    checksum = query(f"SELECT checksum FROM lab.migrations WHERE name={lab.quote(migration)};")
    query(f"UPDATE lab.migrations SET checksum='changed' WHERE name={lab.quote(migration)};")
    run("migrate", succeeds=False)
    query(f"UPDATE lab.migrations SET checksum={lab.quote(checksum)} WHERE name={lab.quote(migration)};")
    run("migrate")
    with NamedTemporaryFile(mode="w", suffix=".sql", dir=ROOT) as broken:
        broken.write("CREATE TABLE commerce.must_rollback(id int); SELECT 1 / 0;")
        broken.flush()
        paths = lab.migrations(["commerce"]) + [Path(broken.name)]
        with patch.object(lab, "migrations", return_value=paths):
            try:
                lab.migrate(["commerce"])
            except subprocess.CalledProcessError:
                pass
            else:
                raise AssertionError("Broken migration succeeded")
    assert query("SELECT to_regclass('commerce.must_rollback') IS NULL;") == "t"


def main():
    with database():
        run("up", "--domain", "telemetry")
        assert query("SELECT to_regnamespace('commerce') IS NULL;") == "t"
        assert "commerce|sem carga" in run("status", "--domain", "commerce").stdout
        telemetry = facts("telemetry")
        run("seed", "--domain", "telemetry", "--seed", "2027", "--replace")
        assert facts("telemetry")["readings_raw"] != telemetry["readings_raw"]
        run("validate", "--domain", "telemetry")
        run("seed", "--domain", "telemetry", "--replace")
        assert facts("telemetry") == telemetry
        check_concurrent_loads()
        run("up")
        print("PASS: telemetry alone, reproducibility and concurrent commerce loads", flush=True)

    with database():
        run("up", "--domain", "commerce")
        assert query("SELECT to_regnamespace('telemetry') IS NULL;") == "t"
        commerce = facts("commerce")
        commerce_meta = metadata("commerce")
        run("up")
        assert facts("commerce") == commerce and metadata("commerce") == commerce_meta
        telemetry = facts("telemetry")
        telemetry_meta = metadata("telemetry")
        with patch.object(lab, "write_domain", side_effect=AssertionError("Repeated seed generated data")):
            lab.seed_data(list(lab.DOMAINS), "small", 2026)
            lab.seed_data(list(lab.DOMAINS), "large", 2027, preserve_existing=True)
        assert metadata("telemetry") == telemetry_meta and metadata("commerce") == commerce_meta
        assert "--replace" in run("seed", "--seed", "2027", succeeds=False).stderr
        assert metadata("commerce") == commerce_meta and facts("commerce") == commerce
        run("seed", "--domain", "commerce", "--seed", "2027", "--replace")
        assert facts("commerce")["orders"] != commerce["orders"]
        assert metadata("telemetry") == telemetry_meta and facts("telemetry") == telemetry
        run("validate")
        run("seed", "--domain", "commerce", "--replace")
        assert facts("commerce") == commerce
        print("PASS: isolated commerce, joint operation, fast repeat and scoped replacement", flush=True)

        check_migration_rollback()
        # Fail the second domain of a joint replacement after commerce's COPY.
        manifests = {d: metadata(d) for d in lab.DOMAINS}
        query("ALTER TABLE telemetry.readings_raw ADD CONSTRAINT reject_test CHECK (ingestion_id < 0) NOT VALID;")
        run("seed", "--replace", "--seed", "2027", succeeds=False)
        assert facts("commerce") == commerce and facts("telemetry") == telemetry
        assert {d: metadata(d) for d in lab.DOMAINS} == manifests
        query("ALTER TABLE telemetry.readings_raw DROP CONSTRAINT reject_test;")
        print("PASS: checksum protection and transaction rollbacks", flush=True)

        query("UPDATE commerce.payments SET amount=amount+1 WHERE payment_id=(SELECT min(payment_id) FROM commerce.payments WHERE status='captured');")
        run("validate", "--domain", "telemetry")
        assert "Conciliação dos pagamentos" in run("validate", "--domain", "commerce", succeeds=False).stderr
        run("validate", succeeds=False)
        run("seed", "--domain", "commerce", "--replace")
        query("""UPDATE commerce.orders SET ordered_at=ordered_at - interval '1 month'
                 WHERE order_id=(SELECT min(order_id) FROM commerce.orders WHERE extract(month FROM ordered_at)=2);""")
        assert "Distribuição mensal" in run("validate", "--domain", "commerce", succeeds=False).stderr
        # A local study column exercises COPY with an explicit target list.
        query("ALTER TABLE commerce.products ADD COLUMN study_tag text NOT NULL DEFAULT 'local';")
        run("seed", "--scale", "medium", "--replace")
        assert query("SELECT count(*) FROM commerce.products WHERE study_tag='local';") == "60"
        run("run", "validation/integrity.sql")
        run("validate")
        assert query("SELECT count(*) FROM commerce.orders;") == "30000"
        print("PASS: independent validation and joint medium load", flush=True)

    with database():
        check_legacy_upgrade()
        print("PASS: legacy metadata and telemetry migration, preservation and explicit upgrade", flush=True)


if __name__ == "__main__":
    main()
