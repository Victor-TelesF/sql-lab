"""Measure the eight synthetic domains together on disposable PostgreSQL volumes."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import threading
from time import monotonic

from integration import ROOT, database, lab, query, run


def catalog():
    root = ROOT / "challenges"
    index = (root / "README.md").read_text(encoding="utf-8")
    rows = re.findall(
        r"^\| ([A-Z]\d+) \| ([^|]+?) \| ([^|]+?) \| (small|medium|large) "
        r"\| \[[^\]]+\]\(([^)]+)\) \|$", index, re.MULTILINE,
    )
    files = {
        path.relative_to(root).as_posix()
        for domain in lab.DOMAINS
        for path in (root / domain).glob("*/*.md")
    }
    assert len(rows) == len({row[0] for row in rows}) == len(files) == 150
    assert {row[-1] for row in rows} == files
    for challenge, _, _, _, file in rows:
        assert (root / file).read_text(encoding="utf-8").startswith(f"# {challenge} ")
    return rows


def sample_storage():
    sample = lab.compose(
        "exec", "-T", "postgres", "sh", "-ec",
        'du -sk "$PGDATA" | cut -f1; du -sk "$PGDATA/pg_wal" | cut -f1; '
        "cat /sys/fs/cgroup/memory.peak 2>/dev/null || "
        "cat /sys/fs/cgroup/memory/memory.max_usage_in_bytes",
        capture_output=True, text=True,
    ).stdout.splitlines()
    return dict(zip(("pgdata_kib", "wal_kib", "container_memory_peak_bytes"), map(int, sample), strict=True))


def census():
    statements = []
    for domain, module in lab.DOMAINS.items():
        for table in module.TABLES:
            name = f"{domain}.{table}"
            statements.append(
                f"SELECT '{domain}', '{table}', count(*), pg_table_size('{name}'), "
                f"pg_indexes_size('{name}') FROM {name};"
            )
    for line in query("\n".join(statements)).splitlines():
        domain, table, rows, data, indexes = line.split("|")
        yield dict(domain=domain, table=table, rows=int(rows), data_bytes=int(data), index_bytes=int(indexes))


def measure(profile):
    with database():
        lab.compose("up", "-d", "--wait", "--wait-timeout", "90")
        baseline_temp = int(query("SELECT temp_bytes FROM pg_stat_database WHERE datname=current_database();"))
        samples = [sample_storage()]
        done = threading.Event()
        failures = []

        def sample():
            try:
                while not done.wait(0.5):
                    samples.append(sample_storage())
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                failures.append(exc)

        monitor = threading.Thread(target=sample)
        monitor.start()
        try:
            start = monotonic()
            run("seed", "--scale", profile)
            loaded = monotonic()
            run("validate")
            validated = monotonic()
            for domain in lab.DOMAINS:
                sql = (ROOT / "tests" / f"{domain}_population.sql").read_text(encoding="utf-8")
                missing = query(sql)
                assert not missing, f"{domain}/{profile}: {missing}"
            if profile == "large":
                low, high, intermediate = map(int, query("""
                    WITH histories AS (
                        SELECT c.customer_id, count(o.order_id) AS n FROM commerce.customers c
                        LEFT JOIN commerce.orders o ON c.customer_id=o.customer_id AND o.status='completed'
                        GROUP BY c.customer_id
                    )
                    SELECT min(n), max(n), count(DISTINCT n) FILTER (WHERE n BETWEEN 1 AND 49) FROM histories;
                """).split("|"))
                assert low == 0 and high > 50 and intermediate >= 2, "C14"
            population_done = monotonic()
        finally:
            done.set()
            monitor.join()
        if failures:
            raise failures[0]
        samples.append(sample_storage())
        return {
            "server_version": query("SHOW server_version;"),
            "load_seconds": round(loaded - start, 3),
            "validation_seconds": round(validated - loaded, 3),
            "population_seconds": round(population_done - validated, 3),
            "sampling_count": len(samples),
            "peaks": {key: max(sample[key] for sample in samples) for key in samples[0]},
            "temp_written_bytes": int(query(
                "SELECT temp_bytes FROM pg_stat_database WHERE datname=current_database();"
            )) - baseline_temp,
            "database_bytes": int(query("SELECT pg_database_size(current_database());")),
            "tables": list(census()),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    rows = catalog()
    report = {
        "seed": 2026,
        "engine": json.loads(subprocess.check_output(
            ["docker", "info", "--format", '{"cpus":{{.NCPU}},"memory_bytes":{{.MemTotal}}}'],
            text=True,
        )),
        "challenge_counts": {profile: sum(row[3] == profile for row in rows) for profile in ("small", "medium", "large")},
        "profiles": {},
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    for profile in ("small", "medium", "large"):
        report["profiles"][profile] = measure(profile)
        temporary = args.report.with_suffix(args.report.suffix + ".partial")
        temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, args.report)
        print(f"PASS: {profile} — eight domains, joint integrity and challenge population", flush=True)


if __name__ == "__main__":
    main()
