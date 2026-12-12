"""Load argo.levels from the NetCDF files of the published snapshot. Usage: load_levels.py DBNAME"""
import io, json, sys, time
from pathlib import Path
import numpy as np, psycopg
from netCDF4 import Dataset

ROOT = Path(__file__).resolve().parents[2]
env = dict(l.split("=", 1) for l in (ROOT / ".env").read_text().split() if "=" in l)
db = sys.argv[1]
url = f"host=127.0.0.1 port={env['POSTGRES_PORT']} dbname={db} user={env['POSTGRES_USER']} password={env['POSTGRES_PASSWORD']}"
VARS = ["PRES", "PRES_QC", "PRES_ADJUSTED", "PRES_ADJUSTED_QC", "PRES_ADJUSTED_ERROR",
        "TEMP", "TEMP_QC", "TEMP_ADJUSTED", "TEMP_ADJUSTED_QC", "TEMP_ADJUSTED_ERROR",
        "PSAL", "PSAL_QC", "PSAL_ADJUSTED", "PSAL_ADJUSTED_QC", "PSAL_ADJUSTED_ERROR"]
VALUES = [v for v in VARS if not v.endswith("_QC")]

def column(nc, name, i):
    # Raw arrays: only the declared fill value is treated as missing. netCDF4's automatic mask would also
    # hide values outside valid_min/valid_max, which are real measurements flagged by the QC variable.
    v = nc[name]
    a = v[i]
    if name.endswith("_QC"):
        out = np.array([bytes(x).decode("ascii", "ignore").strip("\x00 ") for x in a], dtype=object)
        return out, out != ""
    a = np.asarray(a, dtype=np.float32)
    return a, a != np.float32(v._FillValue)

with psycopg.connect(url) as pg:
    cur = pg.cursor()
    snap = cur.execute("select snapshot_id from argo.dataset").fetchone()[0]
    root = ROOT / "data/argo/snapshots" / snap
    files = [r[0] for r in cur.execute("select distinct netcdf_file from argo.profile_files order by 1")]
    cols = "netcdf_file, profile_index, level_index, " + ", ".join(v.lower() for v in VARS)
    t0, total = time.time(), 0
    for n, f in enumerate(files, 1):
        idx = [r[0] for r in cur.execute("select profile_index from argo.profiles where netcdf_file=%s order by 1", [f])]
        buf = io.StringIO()
        with Dataset(root / f) as nc:
            nc.set_auto_maskandscale(False)
            for i in idx:
                cache = {v: column(nc, v, i) for v in VARS}
                present = np.zeros(len(cache["PRES"][0]), bool)
                for v in VALUES:
                    present |= cache[v][1]
                for lv in np.flatnonzero(present):
                    cells = [f, str(i), str(int(lv))]
                    for v in VARS:
                        data, ok = cache[v]
                        cells.append("" if not ok[lv] else (data[lv] if v.endswith("_QC") else str(data[lv])))
                    buf.write(",".join(cells) + "\n")
                    total += 1
        with cur.copy(f"COPY argo.levels ({cols}) FROM STDIN (FORMAT csv, NULL '')") as cp:
            cp.write(buf.getvalue())
        if n % 50 == 0 or n == len(files):
            print(f"{n}/{len(files)} arquivos, {total} níveis, {time.time()-t0:.0f}s", flush=True)
    pg.commit()
    cur.execute("ANALYZE argo.levels")
print("ok", total)
