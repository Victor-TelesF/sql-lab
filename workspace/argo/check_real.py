import sys, time
sys.path.insert(0, ".")
from real_data import argo, postgres
before = postgres.query("SELECT snapshot_id, published_at FROM argo.dataset;")
t = time.time(); r = argo.validate(); print("validate", r, f"{time.time()-t:.0f}s", flush=True)
assert argo.prepare(r["snapshot_id"]) == r
assert postgres.query("SELECT snapshot_id, published_at FROM argo.dataset;") == before
print("prepare repetido preserva a publicação")
