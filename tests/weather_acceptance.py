"""Opt-in weather acceptance using a disposable Compose database."""
from subprocess import CalledProcessError
from time import monotonic
from unittest.mock import patch

from integration import ROOT, database, facts, lab, metadata, query, run


def check_controls():
    # A full day has twelve observation starts. The second local day loses
    # three distinct values, whereas February 29 loses only temperature at 02:00.
    counts = query("""WITH observations AS (
                          SELECT (observed_at AT TIME ZONE INTERVAL '-03:00')::date AS local_day,
                                 quality, relative_humidity_pct, precipitation_mm
                          FROM weather.observations WHERE station_id=1
                      )
                      SELECT local_day, count(*), count(*) FILTER (WHERE quality<>'temperature_error'),
                             count(relative_humidity_pct), count(precipitation_mm)
                      FROM observations WHERE local_day IN ('2023-01-01','2023-01-02','2024-02-29')
                      GROUP BY local_day ORDER BY local_day;""")
    assert counts.splitlines() == [
        "2023-01-01|12|12|12|12",
        "2023-01-02|11|10|11|10",
        "2024-02-29|12|11|12|12",
    ], counts
    assert query("""SELECT min(observed_at), max(observed_at + interval '2 hours')
                    FROM weather.observations WHERE station_id=1;""") == (
        "2023-01-01 03:00:00+00|2026-01-01 03:00:00+00"
    )

    first_slot = "station_id=1 AND observed_at=TIMESTAMPTZ '2023-01-01 03:00+00'"
    for assignment in ("observed_at=observed_at+interval '1 hour'", "relative_humidity_pct=101",
                       "temperature_c=-51", "precipitation_mm=-0.1"):
        try:
            query(f"UPDATE weather.observations SET {assignment} WHERE {first_slot};")
        except CalledProcessError as exc:
            assert "check constraint" in exc.stderr, exc.stderr
        else:
            raise AssertionError(f"Accepted invalid weather value: {assignment}")


def check_mutations():
    control = "station_id=2 AND observed_at=TIMESTAMPTZ '2025-02-12 05:00+00'"
    original = query(f"SELECT temperature_c FROM weather.observations WHERE {control};")
    query(f"UPDATE weather.observations SET temperature_c=38, quality='ok' WHERE {control};")
    result = run("validate", "--domain", "weather", succeeds=False)
    assert "Flags de qualidade meteorológica" in result.stderr, result.stderr
    query(f"UPDATE weather.observations SET temperature_c={original}, quality='temperature_error' WHERE {control};")

    interior_week = """station_id=2 AND quality<>'temperature_error'
                       AND observed_at >= TIMESTAMPTZ '2025-02-10 00:00-03'
                       AND observed_at < TIMESTAMPTZ '2025-02-17 00:00-03'"""
    query(f"UPDATE weather.observations SET temperature_c=temperature_c-8.7 WHERE {interior_week};")
    result = run("validate", "--domain", "weather", succeeds=False)
    assert "Episódio quente válido" in result.stderr, result.stderr
    query(f"UPDATE weather.observations SET temperature_c=temperature_c+8.7 WHERE {interior_week};")

    query("""DELETE FROM weather.observations
             WHERE station_id=1 AND observed_at=TIMESTAMPTZ '2024-02-29 17:00+00';""")
    result = run("validate", "--domain", "weather", succeeds=False)
    assert "Calendário e cobertura" in result.stderr, result.stderr


def measure(profile, seed, population):
    start = monotonic()
    run("seed", "--domain", "weather", "--scale", profile, "--seed", str(seed), "--replace")
    loaded = monotonic()
    run("validate", "--domain", "weather")
    validated = monotonic()
    try:
        missing = query(population)
    except CalledProcessError as exc:
        raise AssertionError(f"{profile} seed={seed} population check failed: {exc.stderr}") from exc
    assert not missing, f"{profile} seed={seed} missing prerequisites: {missing}"
    print(f"{profile} seed={seed} load={loaded - start:.2f}s validate={validated - loaded:.2f}s "
          f"population={monotonic() - validated:.2f}s", flush=True)
    for table in lab.DOMAINS["weather"].TABLES:
        relation = f"weather.{table}"
        stats = query(f"SELECT count(*), pg_table_size('{relation}'), pg_indexes_size('{relation}') FROM {relation};")
        print(f"{table}|{stats}", flush=True)


def main():
    population = (ROOT / "tests/weather_population.sql").read_text(encoding="utf-8")
    with database():
        run("up", "--domain", "weather")
        assert query("SELECT string_agg(domain, ',') FROM lab.dataset;") == "weather"
        assert query("SELECT to_regnamespace('commerce') IS NULL AND to_regnamespace('telemetry') IS NULL "
                     "AND to_regnamespace('finance') IS NULL;") == "t"
        print(query("SHOW server_version;"), flush=True)
        baseline, baseline_meta = facts("weather"), metadata("weather")
        with patch.object(lab, "write_domain", side_effect=AssertionError("Repeated seed generated weather facts")):
            lab.seed_data(["weather"], "small", 2026)
        assert facts("weather") == baseline and metadata("weather") == baseline_meta
        run("up", "--domain", "commerce", "--seed", "2031")
        commerce, commerce_meta = facts("commerce"), metadata("commerce")
        assert facts("weather") == baseline and metadata("weather") == baseline_meta

        check_controls()
        check_mutations()
        measure("small", 2027, population)
        second = facts("weather")
        assert second["stations"] == baseline["stations"]
        assert second["observations"] != baseline["observations"]
        measure("small", 2026, population)
        assert facts("weather") == baseline
        for profile in ("medium", "large"):
            measure(profile, 2026, population)
        assert facts("commerce") == commerce and metadata("commerce") == commerce_meta
        print("PASS: weather controls, mutations, population and isolated replacement", flush=True)


if __name__ == "__main__":
    main()
