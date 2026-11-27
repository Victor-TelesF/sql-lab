"""Infrastructure scenarios and publication prerequisites on a disposable PostgreSQL."""
import subprocess
from time import monotonic
from unittest.mock import patch

from integration import ROOT, database, facts, lab, metadata, query, run


def check_controls():
    # Tuesday lost one collector interval. Thursday's two failed probes have
    # actual resource observations on both edges of the interruption.
    assert query("""SELECT p.available, s.observed_at IS NULL FROM infra.probes p
        LEFT JOIN infra.samples s USING (allocation_id,observed_at)
        WHERE allocation_id=2 AND p.observed_at='2024-01-02 02:15+00';""") == "t|t"
    result = query("""SELECT available, served_rps=0, latency_ms IS NULL
        FROM infra.samples JOIN infra.probes USING (allocation_id,observed_at)
        WHERE allocation_id=2 AND observed_at BETWEEN '2024-01-04 02:45+00' AND '2024-01-04 03:30+00'
        ORDER BY observed_at;""")
    assert result.splitlines() == ["t|f|f", "f|t|t", "f|t|t", "t|f|f"]
    assert query("""SELECT count(*), sum(served_rps)*900, sum(cpu_mcpu)*15/1000
        FROM infra.samples WHERE allocation_id=1 AND observed_at>='2024-01-01 12:00+00'
        AND observed_at<'2024-01-01 13:00+00';""") == "4|360000|120"


def check_mutations():
    checks = (ROOT / "validation/integrity.sql").read_text(encoding="utf-8")
    at_noon = "allocation_id=1 AND observed_at='2024-01-01 12:00+00'"
    mutations = [
        ("UPDATE infra.hosts SET cpu_mcpu=2500 WHERE host_id=1", "capacidade dos hosts"),
        ("UPDATE infra.incidents SET ended_at=ended_at+interval '15 minutes' WHERE kind='outage'", "Cronologia"),
        ("UPDATE infra.probes SET observed_at=observed_at+interval '1 minute' WHERE " + at_noon, "Grade temporal"),
        ("DELETE FROM infra.samples WHERE " + at_noon, "Cobertura e lacuna"),
        ("UPDATE infra.probes SET available=false WHERE observed_at='2024-01-02 02:15+00'", "Sonda, serviço"),
        ("UPDATE infra.samples SET memory_mib=5000 WHERE " + at_noon, "Sonda, serviço"),
        ("UPDATE infra.samples SET latency_ms=40 WHERE " + at_noon, "Sonda, serviço"),
        ("UPDATE infra.samples SET offered_rps=80, served_rps=80, cpu_mcpu=1600 WHERE allocation_id=1 "
         "AND observed_at='2024-01-01 11:45+00'", "janelas de referência"),
    ]
    for change, message in mutations:
        # Inject the change into validation's transaction. On error, closing the
        # session rolls it back, so each mutation starts from the same dataset.
        mutated = checks.replace("SET LOCAL TIME ZONE 'UTC';", "SET LOCAL TIME ZONE 'UTC';\n" + change + ";", 1)
        try:
            lab.psql("\\set lab_domain infra\n" + mutated, capture=True)
        except subprocess.CalledProcessError as exc:
            assert message in exc.stderr, exc.stderr
        else:
            raise AssertionError(change)


def measure(profile, seed):
    start = monotonic()
    run("seed", "--domain", "infra", "--scale", profile, "--seed", str(seed), "--replace")
    loaded = monotonic()
    run("validate", "--domain", "infra")
    validated = monotonic()
    missing = query((ROOT / "tests/infra_population.sql").read_text(encoding="utf-8"))
    assert not missing, missing
    print(f"{profile} {seed} load={loaded-start:.2f}s validate={validated-loaded:.2f}s "
          f"population={monotonic()-validated:.2f}s", flush=True)
    for table in lab.DOMAINS["infra"].TABLES:
        name = f"infra.{table}"
        print(table, query(f"SELECT count(*),pg_table_size('{name}'),pg_indexes_size('{name}') FROM {name};"))


def main():
    with database():
        run("up", "--domain", "infra")
        assert query("SELECT domain FROM lab.dataset;") == "infra"
        print(query("SHOW server_version;"), flush=True)
        original, manifest = facts("infra"), metadata("infra")
        with patch.object(lab, "write_domain", side_effect=AssertionError("Repeated generation")):
            lab.seed_data(["infra"], "small", 2026)
        assert (facts("infra"), metadata("infra")) == (original, manifest)
        check_controls()
        population = (ROOT / "tests/infra_population.sql").read_text(encoding="utf-8")
        # A busy neighbor removes the idle reservation required by I10.
        missing = query("BEGIN; UPDATE infra.samples SET cpu_mcpu=1000 WHERE allocation_id=2 "
                        "AND observed_at='2024-01-01 12:00+00';\n" + population + "\nROLLBACK;")
        assert "I10" in missing.splitlines(), missing
        check_mutations()
        run("up", "--domain", "commerce", "--seed", "2031")
        neighbor = facts("commerce"), metadata("commerce")
        measure("small", 2027)
        changed = facts("infra")
        assert {t for t in original if original[t] != changed[t]} == {"samples"}
        measure("small", 2026)
        assert facts("infra") == original
        for profile in ("medium", "large"):
            measure(profile, 2026)
        assert neighbor == (facts("commerce"), metadata("commerce"))
        print("PASS: infrastructure controls, mutations, population, reproduction and isolation", flush=True)


if __name__ == "__main__":
    main()
