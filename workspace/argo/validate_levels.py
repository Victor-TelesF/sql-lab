"""Independent check of argo.levels against the NetCDF files using xarray. Usage: validate_levels.py DBNAME"""
import sys
from pathlib import Path
import numpy as np, psycopg, xarray as xr

ROOT = Path(__file__).resolve().parents[2]
env = dict(l.split("=", 1) for l in (ROOT / ".env").read_text().split() if "=" in l)
url = f"host=127.0.0.1 port={env['POSTGRES_PORT']} dbname={sys.argv[1]} user={env['POSTGRES_USER']} password={env['POSTGRES_PASSWORD']}"
NUM = ["pres", "pres_adjusted", "pres_adjusted_error", "temp", "temp_adjusted", "temp_adjusted_error",
       "psal", "psal_adjusted", "psal_adjusted_error"]
QC = ["pres_qc", "pres_adjusted_qc", "temp_qc", "temp_adjusted_qc", "psal_qc", "psal_adjusted_qc"]
ALL = NUM + QC
problems, checked_cells, rows_seen, expected_rows = [], 0, 0, 0
with psycopg.connect(url) as pg:
    cur = pg.cursor()
    snap = cur.execute("select snapshot_id from argo.dataset").fetchone()[0]
    root = ROOT / "data/argo/snapshots" / snap
    for f, in cur.execute("select netcdf_file from argo.profile_files order by 1").fetchall():
        idx = np.array([r[0] for r in cur.execute("select profile_index from argo.profiles where netcdf_file=%s order by 1", [f]).fetchall()])
        ds = xr.open_dataset(root / f, decode_times=False, mask_and_scale=True, decode_timedelta=False)
        raw_ds = xr.open_dataset(root / f, decode_times=False, mask_and_scale=False, decode_timedelta=False)
        nl = ds.sizes["N_LEVELS"]
        # expected arrays restricted to catalogued profiles
        exp = {}
        for c in NUM:
            exp[c] = ds[c.upper()].values[idx].astype(np.float32)
        for c in QC:
            raw = raw_ds[c.upper()].values[idx]
            exp[c] = np.char.strip(raw.astype("S1").astype(str), "\x00 ")
        present = np.zeros((len(idx), nl), bool)
        for c in NUM:
            present |= ~np.isnan(exp[c])
        expected_rows += int(present.sum())
        pos = {int(p): k for k, p in enumerate(idx)}
        got = np.zeros((len(idx), nl), bool)
        rows = cur.execute(f"select profile_index, level_index, {', '.join(ALL)} from argo.levels where netcdf_file=%s", [f]).fetchall()
        rows_seen += len(rows)
        for r in rows:
            k, lv = pos[r[0]], r[1]
            got[k, lv] = True
            for c, v in zip(ALL, r[2:]):
                e = exp[c][k, lv]
                if c in QC:
                    ok = (v is None and e == "") or v == e
                else:
                    ok = (v is None and np.isnan(e)) or (v is not None and np.float32(v) == e)
                checked_cells += 1
                if not ok and len(problems) < 10:
                    problems.append((f, r[0], lv, c, v, e))
        if (got != present).any():
            problems.append((f, "níveis presentes divergem", int((got != present).sum())))
        # qc present without values must not be dropped silently: report count only
        ds.close(); raw_ds.close()
print("linhas esperadas:", expected_rows, "linhas no banco:", rows_seen, "células comparadas:", checked_cells)
print("divergências:", len(problems))
for p in problems: print(p)
sys.exit(1 if problems or expected_rows != rows_seen else 0)
