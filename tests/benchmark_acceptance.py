"""Disposable PostgreSQL checks for the benchmark dataset and v1 experiments."""
import argparse
import json
from pathlib import Path
import subprocess
from time import monotonic
from unittest.mock import patch

from integration import ROOT, database, facts, lab, metadata, query, run
from domains.benchmark import measure


def check_control():
    # Rows on the boundary and equal timestamps distinguish the two ORDER BY keys.
    fixture = """CREATE TEMP TABLE events (LIKE benchmark.events);
    INSERT INTO events VALUES
    (11,2,'2024-01-01 00:29+00',true,300,0),
    (10,2,'2024-01-01 00:29+00',false,30,500),
    (13,2,'2024-01-01 00:30+00',true,320,0),
    (12,2,'2024-01-01 00:29+00',true,310,0);
    """
    recent = (measure.WORKLOAD / "recent.sql").read_text().format(account_id=2).replace("benchmark.events", "events")
    failures = (measure.WORKLOAD / "failures.sql").read_text().replace("benchmark.events", "events")
    window = (measure.WORKLOAD / "window.sql").read_text().format(minutes=30).replace("benchmark.events", "events")
    volume = (measure.WORKLOAD / "volume.sql").read_text().format(account_id=2).replace("benchmark.events", "events")
    output = query(f"{fixture}\n{recent};\n{failures};\n{window};\n{volume};").splitlines()
    assert [line.split("|")[0] for line in output[:6]] == ["13", "12", "11", "10", "11", "12"], output
    assert output[6:] == ["2|3|500", "4|500"], output


def check_mutations():
    checks = (ROOT / "validation/integrity.sql").read_text(encoding="utf-8")
    alterations = (
        ("DELETE FROM benchmark.events WHERE event_id=1", "Contagem e grade de benchmark"),
        ("UPDATE benchmark.events SET account_id=2 WHERE event_id=1", "Concentração e falhas de benchmark"),
        ("UPDATE benchmark.events SET account_id=5 WHERE event_id=81", "Cobertura das contas raras de benchmark"),
        ("UPDATE benchmark.events SET failed=false, latency_ms=40, response_bytes=300 WHERE failed AND event_id<=100",
         "Concentração e falhas de benchmark"),
    )
    for change, message in alterations:
        mutated = checks.replace("SET LOCAL TIME ZONE 'UTC';", f"SET LOCAL TIME ZONE 'UTC';\n{change};", 1)
        try:
            lab.psql("\\set lab_domain benchmark\n" + mutated, capture=True)
        except subprocess.CalledProcessError as exc:
            assert message in exc.stderr, exc.stderr
        else:
            raise AssertionError(change)


def profile(scale, seed):
    started = monotonic()
    run("seed", "--domain", "benchmark", "--scale", scale, "--seed", str(seed), "--replace")
    loaded = monotonic()
    run("validate", "--domain", "benchmark")
    validated = monotonic()
    missing = query((ROOT / "tests/benchmark_population.sql").read_text(encoding="utf-8"))
    assert not missing, missing
    print(f"{scale} {seed} load={loaded-started:.2f}s validate={validated-loaded:.2f}s "
          f"population={monotonic()-validated:.2f}s", flush=True)
    for table in lab.DOMAINS["benchmark"].TABLES:
        name = f"benchmark.{table}"
        print(table, query(f"SELECT count(*),pg_table_size('{name}'),pg_indexes_size('{name}') FROM {name};"))


def compare(scale, reports):
    statement = "SELECT indexname FROM pg_indexes WHERE schemaname='benchmark' ORDER BY indexname;"
    initial_indexes = query(statement)
    report = measure.measure(warmups=1, repetitions=5)
    assert query(statement) == initial_indexes
    assert report["cases"]["window_wide"]["parameters"] == {"minutes": {"small": 150, "medium": 3750, "large": 30000}[scale]}
    expected = {"recent_hot": 50, "recent_rare": 20 if scale == "small" else 50,
                "recent_empty": 0, "window_narrow": 203, "window_wide": 203,
                "failures": 30, "volume_hot": 1, "volume_rare": 1}
    indexed = report["phases"]["indexed"]
    baseline = report["phases"]["baseline"]
    assert indexed["statistics"] == baseline["statistics"]
    assert indexed["table_bytes"] == baseline["table_bytes"]
    assert report["additional_index_bytes"] > 0
    assert set(indexed["cases"]) == set(expected)
    for case, rows in expected.items():
        assert (indexed["cases"][case]["equal"], indexed["cases"][case]["rows"]) == (True, rows)
        assert all(len(phase["cases"][case]["plans"]) == 5 for phase in report["phases"].values())
        print(scale, case, baseline["cases"][case]["execution_ms"], indexed["cases"][case]["execution_ms"])
    print(scale, "additional_index_bytes", report["additional_index_bytes"], flush=True)
    if reports:
        (reports / f"{scale}-2026.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, help="Diretório para os relatórios JSON das três escalas.")
    args = parser.parse_args()
    if args.reports:
        args.reports.mkdir(parents=True, exist_ok=True)
    with database():
        run("up", "--domain", "benchmark")
        assert query("SELECT domain FROM lab.dataset;") == "benchmark"
        print(query("SHOW server_version;"), flush=True)
        original, first_manifest = facts("benchmark"), metadata("benchmark")
        with patch.object(lab, "write_domain", side_effect=AssertionError("Repeated generation")):
            lab.seed_data(["benchmark"], "small", 2026)
        assert (facts("benchmark"), metadata("benchmark")) == (original, first_manifest)
        check_control()
        check_mutations()
        run("up", "--domain", "commerce", "--seed", "2031")
        neighbor = facts("commerce"), metadata("commerce")
        profile("small", 2027)
        changed = facts("benchmark")
        assert {t for t in original if original[t] != changed[t]} == {"events"}
        for scale in ("small", "medium", "large"):
            profile(scale, 2026)
            if scale == "small":
                assert facts("benchmark") == original
            compare(scale, args.reports)
        assert neighbor == (facts("commerce"), metadata("commerce"))
        print("PASS: benchmark controls, mutations, population, reproduction, isolation and result equivalence", flush=True)


if __name__ == "__main__":
    main()
