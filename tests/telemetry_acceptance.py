"""Lot 3 acceptance on disposable PostgreSQL. Run from the repository root."""
from concurrent.futures import ThreadPoolExecutor
from subprocess import CalledProcessError
from time import monotonic

from integration import ROOT, database, facts, lab, query, run


# Manually selected receipts: oldest despite higher ID, smallest ID at the same
# instant, and an invalid first receipt that must not be replaced by a valid one.
CONTROL = """
WITH raw(event, id, minute, temperature) AS (
    VALUES ('order',10,9,22), ('order',11,6,24),
           ('tie',21,4,28), ('tie',20,4,26),
           ('invalid',30,5,NULL), ('invalid',31,6,20)
), first_receipts AS (
    SELECT DISTINCT ON (event) * FROM raw ORDER BY event, minute, id
)
SELECT event,id,coalesce(temperature BETWEEN -40 AND 85,false) FROM first_receipts ORDER BY event;
"""

CANONICAL = """
SELECT md5(string_agg(receipt::text, E'\\n' ORDER BY source_event_id))
FROM (SELECT DISTINCT ON (source_event_id) * FROM telemetry.readings_raw
      ORDER BY source_event_id, received_at, ingestion_id) receipt;
"""


def measure(profile, seed):
    start = monotonic()
    run("seed", "--domain", "telemetry", "--scale", profile, "--seed", str(seed), "--replace")
    loaded = monotonic()
    run("validate", "--domain", "telemetry")
    validated = monotonic()
    rows = query("""SELECT relname, pg_table_size(oid), pg_indexes_size(oid) FROM pg_class
        WHERE relnamespace='telemetry'::regnamespace AND relkind='r' ORDER BY relname;""")
    print(f"{profile} seed={seed}: load {loaded-start:.2f}s, validate {validated-loaded:.2f}s", flush=True)
    for row in rows.splitlines():
        name, data_bytes, index_bytes = row.split("|")
        print(name, query(f"SELECT count(*) FROM telemetry.{name}"), data_bytes, index_bytes, flush=True)


def check_replay():
    baseline = facts("telemetry")
    first = query(CANONICAL)
    assert query("SELECT telemetry.reprocess_batch(1);") == "0"
    assert facts("telemetry") == baseline

    size = int(query("SELECT count(*) FROM telemetry.readings_raw WHERE batch_id=2;"))
    assert size > 0
    with ThreadPoolExecutor(2) as pool:
        result = pool.map(query, ["SELECT telemetry.reprocess_batch(2);"] * 2)
        assert sorted(map(int, result)) == [0, size]
    after = facts("telemetry")
    assert after["reprocessed_receipts"] != baseline["reprocessed_receipts"]
    for table in ("sensors", "ingestion_batches", "readings_raw"):
        assert after[table] == baseline[table]
    assert query(CANONICAL) == first
    assert query("SELECT telemetry.reprocess_batch(2);") == "0"
    rejected = (
        ("SELECT telemetry.reprocess_batch(-1);", "Lote de ingestão desconhecido"),
        ("""BEGIN;
            INSERT INTO telemetry.ingestion_batches VALUES
                (-1, statement_timestamp(), statement_timestamp()+interval '1 day');
            SELECT telemetry.reprocess_batch(-1); ROLLBACK;""", "Lote de ingestão ainda aberto"),
    )
    for sql, message in rejected:
        try:
            query(sql)
        except CalledProcessError as exc:
            assert message in exc.stderr
        else:
            raise AssertionError(message)
    assert facts("telemetry") == after
    run("validate", "--domain", "telemetry")

    query("DELETE FROM telemetry.reprocessed_receipts WHERE ingestion_id=(SELECT min(ingestion_id) FROM telemetry.reprocessed_receipts);")
    assert "Reprocessamento do lote" in run("validate", "--domain", "telemetry", succeeds=False).stderr
    assert query("SELECT telemetry.reprocess_batch(1);") == "1"
    assert facts("telemetry")["readings_raw"] == baseline["readings_raw"]
    run("validate", "--domain", "telemetry")


def check_loss_and_conflict():
    query("""UPDATE telemetry.readings_raw SET received_at=received_at+interval '1 minute'
             WHERE ingestion_id=107 AND source_event_id='evt-000000053';""")
    assert "desempate de conflito" in run("validate", "--domain", "telemetry", succeeds=False).stderr
    query("""UPDATE telemetry.readings_raw SET received_at=received_at-interval '1 minute'
             WHERE ingestion_id=107 AND source_event_id='evt-000000053';
             DELETE FROM telemetry.reprocessed_receipts p USING telemetry.readings_raw r
             WHERE p.ingestion_id=r.ingestion_id AND r.sensor_code='S0004';
             DELETE FROM telemetry.readings_raw WHERE sensor_code='S0004';""")
    assert "Cobertura por sensor" in run("validate", "--domain", "telemetry", succeeds=False).stderr


def main():
    population = (ROOT / "tests/telemetry_population.sql").read_text(encoding="utf-8")
    with database():
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        print(query("SHOW server_version;"), flush=True)
        for profile, seed in (("small", 2026), ("small", 2027), ("medium", 2026), ("large", 2026)):
            measure(profile, seed)
            missing = query(population)
            assert not missing, missing
            if profile == "small" and seed == 2026:
                assert query(CONTROL).splitlines() == ["invalid|30|f", "order|11|t", "tie|20|t"]
                check_replay()
                check_loss_and_conflict()
                print("PASS: canonical controls, replay, raw preservation and controlled failures", flush=True)
        print("PASS: challenge population in all four profile/seed combinations", flush=True)


if __name__ == "__main__":
    main()
