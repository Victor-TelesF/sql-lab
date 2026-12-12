"""Exercise real_data.argo publication against a disposable database. Usage: test_publish.py DBNAME"""
import sys, time
sys.path.insert(0, ".")
import lab
lab.PSQL_SHELL = lab.PSQL_SHELL.replace('"$POSTGRES_DB"', sys.argv[1])
from real_data import argo, postgres, snapshots
sid = next(p.name for p in (lab.ROOT / "data/argo/snapshots").iterdir())
t = time.time()
result = argo.prepare(sid); print("prepare", result, f"{time.time()-t:.0f}s", flush=True)
t = time.time()
assert argo.validate() == result; print("validate ok", f"{time.time()-t:.0f}s", flush=True)
assert argo.prepare(sid) == result; print("prepare repetido ok")
print(postgres.query("SELECT count(*) FROM argo.levels;"), postgres.query("SELECT snapshot_id FROM argo.dataset;")[:12])
