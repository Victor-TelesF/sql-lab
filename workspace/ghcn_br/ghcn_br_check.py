"""Independent check of ghcn_br.observations against NOAA by_station CSVs for a sample of stations."""
import csv, gzip, io, random, sys, tempfile
from collections import Counter
from datetime import date
from pathlib import Path
sys.path.insert(0, ".")
from real_data import postgres, snapshots, ghcn_br

# Reference stations of the GH challenges, always in the sample.
REFERENCE = {"BR00E3-0520", "BR037041370", "BR038983570", "BRM00082193", "BRM00083208", "BRM00083827"}

snap = snapshots.read_snapshot("ghcn_br", next(p.name for p in (snapshots.dataset_root("ghcn_br") / "snapshots").iterdir() if len(p.name) == 64))
stations = sorted(f["name"][4:-4] for f in snap.files if f["name"].startswith("all/"))
rng = random.Random(2026)
sample = sorted(set(rng.sample(stations, 40)) | REFERENCE | {"BR001943012"})
total = 0
with tempfile.TemporaryDirectory() as tmp:
    for st in sample:
        entry = snapshots.download(Path(tmp), f"{st}.csv.gz", f"{ghcn_br.BASE}by_station/{st}.csv.gz")
        expected = Counter()
        with gzip.open(Path(tmp) / f"{st}.csv.gz", "rt", encoding="ascii", newline="") as f:
            for station, day, element, value, m, q, s, _ in csv.reader(f):
                if "19910101" <= day <= "20201231" and element in ("PRCP", "TMAX", "TMIN"):
                    expected[station, date.fromisoformat(day).isoformat(), element, value if value != "-9999" else "", m, q, s] += 1
        got = postgres.query(f"""COPY (SELECT station_id, observed_on, element, value_tenths, measurement_flag, quality_flag, source_flag
            FROM ghcn_br.observations WHERE station_id='{st}'
              AND coalesce(value_tenths::text, measurement_flag, quality_flag, source_flag) IS NOT NULL) TO STDOUT WITH (FORMAT csv);""")
        observed = Counter(map(tuple, csv.reader(got.splitlines())))
        assert observed == expected, (st, len(observed), len(expected))
        total += sum(expected.values())
print("estações conferidas:", len(sample), "linhas com conteúdo:", total, "sem divergências")
