"""Opt-in integration checks, isolated disposable Compose project."""
import os
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lab

project = "sql-lab-test-" + uuid.uuid4().hex[:12]
os.environ["COMPOSE_PROJECT_NAME"] = project
os.environ["POSTGRES_PORT"] = "0"
os.environ["POSTGRES_USER"] = "lab"
os.environ["POSTGRES_PASSWORD"] = "integration_local_only"
os.environ["POSTGRES_DB"] = "sql_lab"


def run(*args, succeeds=True):
    result = subprocess.run([sys.executable, "lab.py", *args], cwd=ROOT, text=True, capture_output=True)
    if (result.returncode == 0) != succeeds:
        raise AssertionError(f"Unexpected exit for {args}: {result.stdout}\n{result.stderr}")
    return result


def query(sql):
    return lab.psql(sql, capture=True).stdout.strip()


def snapshot():
    parts = []
    for domain, tables in lab.DOMAINS.items():
        for table in tables:
            parts.append(query(f"SELECT md5(string_agg(t::text, E'\\n' ORDER BY t::text)) FROM {domain}.{table} t;"))
    parts.append(query("SELECT manifest::text FROM lab.dataset;"))
    return parts


def main():
    try:
        run("up")
        before = snapshot()
        run("up")
        assert snapshot() == before, "Repeated up changed data"
        print("PASS: fresh setup and identical repeated up", flush=True)

        run("seed", "--seed", "2027", succeeds=False)
        assert snapshot() == before, "Refused seed changed data"
        run("seed", "--seed", "2027", "--replace")
        assert snapshot() != before, "Different seed did not change data"
        run("seed", "--replace")
        assert snapshot() == before, "Original seed was not reproduced"
        print("PASS: explicit replacement and reproducibility", flush=True)

        query("ALTER TABLE commerce.products ADD CONSTRAINT reject_test CHECK(list_price > 1000000) NOT VALID;")
        run("seed", "--replace", succeeds=False)
        assert snapshot() == before, "Failed load did not roll back"
        query("ALTER TABLE commerce.products DROP CONSTRAINT reject_test;")
        print("PASS: failed replacement preserves previous dataset", flush=True)

        migration = query("SELECT name FROM lab.migrations ORDER BY name LIMIT 1;")
        checksum = query(f"SELECT checksum FROM lab.migrations WHERE name={lab.quote(migration)};")
        query(f"UPDATE lab.migrations SET checksum='changed' WHERE name={lab.quote(migration)};")
        run("migrate", succeeds=False)
        query(f"UPDATE lab.migrations SET checksum={lab.quote(checksum)} WHERE name={lab.quote(migration)};")
        run("migrate")
        print("PASS: migration checksum mismatch is rejected", flush=True)

        original = lab.migrations
        broken = ROOT / ".work" / f"broken-{project}.sql"
        broken.write_text("CREATE TABLE commerce.must_rollback(id int); SELECT 1 / 0;", encoding="utf-8")
        try:
            lab.migrations = lambda: original() + [broken]
            try:
                lab.migrate()
            except subprocess.CalledProcessError:
                pass
            else:
                raise AssertionError("Broken migration succeeded")
            assert query("SELECT to_regclass('commerce.must_rollback') IS NULL;") == "t"
        finally:
            lab.migrations = original
            broken.unlink()
        print("PASS: migration batch rolls back on failure", flush=True)

        query("UPDATE commerce.payments SET amount=amount+1 WHERE payment_id=(SELECT min(payment_id) FROM commerce.payments WHERE status='captured');")
        run("validate", succeeds=False)
        run("seed", "--replace")
        run("validate")
        print("PASS: independent validation detects financial corruption", flush=True)

        run("seed", "--scale", "medium", "--replace")
        run("validate")
        assert query("SELECT count(*) FROM commerce.orders;") == "30000"
        print("PASS: medium-scale load and independent validation", flush=True)
        print("Integration checks passed.", flush=True)
    finally:
        # Only the unique project allocated by this invocation is removed.
        assert project.startswith("sql-lab-test-") and os.environ["COMPOSE_PROJECT_NAME"] == project
        lab.compose("--project-name", project, "down", "--volumes")


if __name__ == "__main__":
    main()
