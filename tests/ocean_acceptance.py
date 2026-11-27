"""Opt-in oceanography acceptance. All writes use a disposable Compose volume."""
from time import monotonic
from unittest.mock import patch

from integration import ROOT, database, facts, lab, metadata, query, run


def check_controls():
    # One complete circular turn has four cardinal vectors. The preceding
    # sample at north points one degree west, even though its bearing is 359°.
    controls = query("""
        WITH sample AS (
            SELECT direction_deg, east_m_s, north_m_s, speed_m_s,
                   lag(direction_deg) OVER (ORDER BY observed_at) AS previous
            FROM ocean.currents WHERE point_id=1 AND depth_m=2
        )
        SELECT direction_deg::int, bool_and(CASE direction_deg
            WHEN 0 THEN east_m_s=0 AND north_m_s=speed_m_s AND coalesce(previous=359,true)
            WHEN 90 THEN east_m_s=speed_m_s AND north_m_s=0
            WHEN 180 THEN east_m_s=0 AND north_m_s=-speed_m_s
            WHEN 270 THEN east_m_s=-speed_m_s AND north_m_s=0 END), count(*)
        FROM sample WHERE direction_deg IN (0,90,180,270) GROUP BY direction_deg ORDER BY 1;
    """)
    assert controls.splitlines() == ["0|t|8", "90|t|8", "180|t|8", "270|t|8"], controls


def check_mutations():
    first = "point_id=1 AND observed_at=TIMESTAMPTZ '2024-01-01 00:00+00'"
    query(f"UPDATE ocean.currents SET speed_m_s=speed_m_s+0.01 WHERE depth_m=2 AND {first};")
    assert "Intensidade e rumo" in run("validate", "--domain", "ocean", succeeds=False).stderr
    query(f"UPDATE ocean.currents SET speed_m_s=speed_m_s-0.01 WHERE depth_m=2 AND {first};")

    query(f"UPDATE ocean.levels SET level_m=level_m+0.01 WHERE {first};")
    assert "Periodicidade do nível" in run("validate", "--domain", "ocean", succeeds=False).stderr
    query(f"UPDATE ocean.levels SET level_m=level_m-0.01 WHERE {first};")

    # Inverting every cycle preserves periodicity but moves the channel by half a tide.
    query("UPDATE ocean.levels SET level_m=-level_m WHERE point_id=2;")
    assert "Fase da maré" in run("validate", "--domain", "ocean", succeeds=False).stderr
    query("UPDATE ocean.levels SET level_m=-level_m WHERE point_id=2;")

    # Rescale a whole deep series coherently, excluding the due-east phase probe.
    deep_filter = "point_id=2 AND depth_m=8 AND north_m_s<>0"
    query(f"""UPDATE ocean.currents SET east_m_s=east_m_s*2, north_m_s=north_m_s*2,
              speed_m_s=speed_m_s*2 WHERE {deep_filter};""")
    assert "Atenuação e atraso" in run("validate", "--domain", "ocean", succeeds=False).stderr
    query(f"""UPDATE ocean.currents SET east_m_s=east_m_s/2, north_m_s=north_m_s/2,
              speed_m_s=speed_m_s/2 WHERE {deep_filter};""")

    # Move every 359-degree sample coherently, retaining vector consistency and period.
    query("""UPDATE ocean.currents SET direction_deg=358, east_m_s=speed_m_s*sind(358),
             north_m_s=speed_m_s*cosd(358) WHERE point_id=1 AND depth_m=2 AND direction_deg=359;""")
    assert "Passagem de 359°" in run("validate", "--domain", "ocean", succeeds=False).stderr

    query(f"DELETE FROM ocean.currents WHERE depth_m=8 AND {first};")
    assert "Grade de nível" in run("validate", "--domain", "ocean", succeeds=False).stderr


def measure(profile, seed, population):
    start = monotonic()
    run("seed", "--domain", "ocean", "--scale", profile, "--seed", str(seed), "--replace")
    loaded = monotonic()
    run("validate", "--domain", "ocean")
    validated = monotonic()
    missing = query(population)
    assert not missing, f"{profile} seed={seed} missing prerequisites: {missing}"
    print(f"{profile} seed={seed} load={loaded-start:.2f}s validate={validated-loaded:.2f}s "
          f"population={monotonic()-validated:.2f}s", flush=True)
    for table in lab.DOMAINS["ocean"].TABLES:
        relation = f"ocean.{table}"
        print(table, query(f"SELECT count(*), pg_table_size('{relation}'), pg_indexes_size('{relation}') "
                           f"FROM {relation};"), flush=True)


def main():
    population = (ROOT / "tests/ocean_population.sql").read_text(encoding="utf-8")
    with database():
        run("up", "--domain", "ocean")
        assert query("SELECT domain FROM lab.dataset;") == "ocean"
        assert query("SELECT count(*) FROM pg_namespace WHERE nspname IN "
                     "('commerce','telemetry','finance','weather');") == "0"
        print(query("SHOW server_version;"), flush=True)
        original, manifest = facts("ocean"), metadata("ocean")
        with patch.object(lab, "write_domain", side_effect=AssertionError("Repeated generation")):
            lab.seed_data(["ocean"], "small", 2026)
        assert metadata("ocean") == manifest and facts("ocean") == original
        run("up", "--domain", "commerce", "--seed", "2031")
        commerce = facts("commerce"), metadata("commerce")
        assert facts("ocean") == original and metadata("ocean") == manifest
        check_controls()
        check_mutations()
        measure("small", 2027, population)
        changed = facts("ocean")
        assert changed["points"] == original["points"]
        assert all(changed[t] != original[t] for t in ("levels", "currents"))
        measure("small", 2026, population)
        assert facts("ocean") == original
        for profile in ("medium", "large"):
            measure(profile, 2026, population)
        assert commerce == (facts("commerce"), metadata("commerce"))
        print("PASS: ocean controls, mutations, population, reproduction and isolation", flush=True)


if __name__ == "__main__":
    main()
