"""Compare the v1 workload in one PostgreSQL session and emit a JSON report."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

import lab

WORKLOAD = Path(__file__).resolve().parent / "workloads" / "v1"
EXPLAIN = "EXPLAIN (ANALYZE, BUFFERS, SETTINGS, TIMING OFF, FORMAT JSON)"
CASES = {
    "recent_hot": ("recent", "observed_at DESC, event_id DESC", {"account_id": 1}),
    "recent_rare": ("recent", "observed_at DESC, event_id DESC", {"account_id": 4}),
    "recent_empty": ("recent", "observed_at DESC, event_id DESC", {"account_id": 204}),
    "window_narrow": ("window", "account_id", {"minutes": 10}),
    "window_wide": ("window", "account_id", {"minutes": ":wide_minutes"}),
    "failures": ("failures", "observed_at, event_id", {}),
    "volume_hot": ("volume", "events", {"account_id": 1}),
    "volume_rare": ("volume", "events", {"account_id": 4}),
}
PHASES = ("baseline", "indexed")

ENVIRONMENT = """
SELECT jsonb_build_object(
    'postgresql', version(),
    'dataset', (SELECT manifest FROM lab.dataset WHERE domain='benchmark'),
    'wide_window_minutes', :wide_minutes,
    'settings', (SELECT jsonb_object_agg(name, jsonb_build_object('value', setting, 'unit', unit))
                 FROM pg_settings WHERE category LIKE 'Query Tuning%'
                 OR name IN ('shared_buffers', 'work_mem', 'maintenance_work_mem', 'max_parallel_workers',
                             'track_io_timing', 'default_statistics_target', 'TimeZone'))
);
"""

RELATION_STATE = """
SELECT jsonb_build_object(
    'table_bytes', pg_table_size('benchmark.events'),
    'index_bytes', pg_indexes_size('benchmark.events'),
    'indexes', (SELECT jsonb_object_agg(indexname, jsonb_build_object(
                    'definition', indexdef, 'bytes', pg_relation_size(format('%I.%I', schemaname, indexname))))
                FROM pg_indexes WHERE schemaname='benchmark' AND tablename='events'),
    'statistics', (SELECT jsonb_agg(to_jsonb(s) ORDER BY attname)
                   FROM pg_stats s WHERE schemaname='benchmark' AND tablename='events')
);
"""


def script(sources, warmups, repetitions):
    yield rf"""
BEGIN;
SET LOCAL TIME ZONE 'UTC';
SET LOCAL statement_timeout = '120s';
SET LOCAL lock_timeout = '5s';
DO $$ BEGIN PERFORM pg_advisory_xact_lock({lab.LOCK}); END $$;
LOCK TABLE benchmark.events IN SHARE MODE;
SELECT (manifest #>> '{{dimensions,events}}')::bigint / 100 * 3 / 4 AS wide_minutes
FROM lab.dataset WHERE domain='benchmark' \gset
{ENVIRONMENT}
"""
    for phase in PHASES:
        if phase == "indexed":
            yield sources["indexes.sql"]
        yield RELATION_STATE
        for case, (query_name, order_by, values) in CASES.items():
            query = sources[f"{query_name}.sql"].format(**values).strip()
            result = f"COALESCE(jsonb_agg(to_jsonb(r) ORDER BY {order_by}), '[]'::jsonb)"
            if phase == "baseline":
                yield rf"SELECT {result} AS result_{case} FROM ({query}) r \gset"
            else:
                yield f"""SELECT jsonb_build_object('equal', result = :'result_{case}'::jsonb,
                    'rows', jsonb_array_length(result))
                    FROM (SELECT {result} AS result FROM ({query}) r) results;"""
            explain_query = f"{EXPLAIN}\n{query};"
            yield r"\o /dev/null"
            yield from (explain_query for _ in range(warmups))
            yield r"\o"
            yield from (explain_query for _ in range(repetitions))
    yield "ROLLBACK;"


def json_records(output):
    decoder = json.JSONDecoder()
    end = 0
    while end < len(output):
        if output[end].isspace():
            end += 1
            continue
        record, end = decoder.raw_decode(output, end)
        yield record


def measure(warmups, repetitions):
    sources = {path.name: path.read_text(encoding="utf-8") for path in sorted(WORKLOAD.glob("*.sql"))}
    output = lab.psql("\n".join(script(sources, warmups, repetitions)), capture=True).stdout
    records = json_records(output)
    environment = next(records)
    report = {
        "workload_version": WORKLOAD.name,
        "workload_sha256": {name: sha256(sql.encode()).hexdigest() for name, sql in sources.items()},
        "client_host": {"platform": platform.platform(), "logical_cpus": os.cpu_count()},
        "warmups_per_case": warmups,
        "repetitions_per_case": repetitions,
        **environment,
        "cases": {
            case: {"query": f"{name}.sql", "result_order": order_by,
                   "parameters": {key: environment["wide_window_minutes"] if value == ":wide_minutes" else value
                                  for key, value in values.items()}}
            for case, (name, order_by, values) in CASES.items()
        },
        "phases": {},
    }
    for phase in PHASES:
        state = next(records)
        state["cases"] = {}
        for case in CASES:
            comparison = next(records) if phase == "indexed" else {}
            if comparison.get("equal") is False:
                raise ValueError(f"Resultado divergente entre as fases: {case}")
            plans = [next(records)[0] for _ in range(repetitions)]
            times = [plan["Execution Time"] for plan in plans]
            state["cases"][case] = {**comparison, "execution_ms": times, "median_ms": median(times), "plans": plans}
        report["phases"][phase] = state
    report["additional_index_bytes"] = report["phases"]["indexed"]["index_bytes"] - report["phases"]["baseline"]["index_bytes"]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--repetitions", type=int, default=5)
    args = parser.parse_args()
    if min(args.warmups, args.repetitions) < 1:
        parser.error("Aquecimentos e repetições devem ser positivos.")
    try:
        report = measure(args.warmups, args.repetitions)
    except (subprocess.CalledProcessError, ValueError) as exc:
        print(getattr(exc, "stderr", None) or str(exc), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
