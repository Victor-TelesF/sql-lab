"""Prepare the PostgreSQL study database when the Compose project starts.

The synthetic domains are always generated. Real sources come from the local
snapshots in the data directory; when a snapshot is missing, sources with a
public download are acquired from their official origin first. Sources that
need files fetched by hand are skipped with a notice instead of failing.

SQL_LAB_REAL_DATA selects the real sources: ``basic`` (default), ``full``,
``none`` or a comma-separated list of source names.
"""

import argparse
from importlib import import_module
import os
import subprocess
import sys
import time

import lab
from real_data import catalog, postgres, snapshots


# Snapshot accepted for each source in this repository. A local copy is used
# when present; otherwise the source is acquired again (see ACQUIRABLE).
PINNED = {
    "comcat": "191117a0922f17a785cb7e97448f7554a5a181b49bf27964cd933e49fadad6ca",
    "argo": "9733d83cbc691d8d73d80746f0b79cfe80dffefdd0b00645c3a914bb712be575",
    "eia930": "5555fe3e0e18821f4843c206bb8cb89a419b222f6b2ff2ec6e137380c7ff8d1f",
    "sec": "9285be6aea5405132c6ca542eafb80c8f32c968822d3e0607918b4e6e54d4c76",
    "ghcn": "9ea97bd6ba8ef319715a1be4496235f6e98337eac476e019ae76ff00ba5e17e4",
    "ghcn_br": "7a4dfdd36251e8539c46b24247823213741bfb30c679670841a60f5478984aba",
    "bea": "82c954b0f80d8e4f31130a215aa549889813df15800a987b9d3cd1be536e4ca2",
    "exoplanets": "08d1d4407b6c3cc4d78bd2c177666deedd2ef0e0304b96201ec7a442ac8a125b",
    "world_bank": "d256702cdca8596f35caf05dbb1321016e192f23763f2f2b623592400ffab021",
    "mrts": "1ee7489b498041a765183685682c2e0693b9c6d11309b6e77b922dc186630fd8",
    "m3": "2d6cf8a057da29285769ad8cdbecc3e3b16a1398d32bacb509844ad311011d3c",
    "bls_cpi": "2d78ec86e4f2f6bb036e176a32fc71d3c2af9676b5be80d8fd67124bf0eec23e",
    "nhtsa": "8aa8bf150c46773ce9507776679b0981e5dcd1cfd40d2addc1cd5a6387e88c22",
    "tlc": "e924933153733ea3a69b644eeb01dc5c03fccdeff2e113a114653a971b0512a8",
}

# Sources whose default acquisition downloads the documented slice without
# manual steps. The others need files placed by hand (see the dictionaries).
# M3 accepts only the evaluated edition, which the Census site no longer serves.
ACQUIRABLE = {"comcat", "argo", "eia930", "ghcn", "ghcn_br", "bea", "exoplanets",
              "world_bank", "mrts", "tlc"}

TIERS = {
    "none": (),
    "basic": ("comcat", "eia930", "sec", "ghcn", "bea", "exoplanets", "world_bank",
              "mrts", "m3", "bls_cpi", "nhtsa"),
}
TIERS["full"] = TIERS["basic"] + ("ghcn_br", "argo", "tlc")

MANUAL_HELP = "docs/datasets/operations.md"


def selected_sources():
    choice = os.environ.get("SQL_LAB_REAL_DATA", "basic").strip().lower() or "basic"
    if choice in TIERS:
        return list(TIERS[choice])
    names = [name.strip() for name in choice.split(",") if name.strip()]
    unknown = sorted(set(names) - set(PINNED))
    if unknown:
        raise ValueError(f"SQL_LAB_REAL_DATA: fontes desconhecidas {unknown}. "
                         f"Use basic, full, none ou uma lista de {sorted(PINNED)}.")
    return names


def already_published(source):
    return postgres.query(rf"""
SELECT to_regclass('{source}.dataset') IS NOT NULL AS has_manifest \gset
\if :has_manifest
SELECT EXISTS (SELECT FROM {source}.dataset{' WHERE singleton' if source != 'tlc' else ''});
\else
SELECT false;
\endif
""") == "t"


def has_snapshot(source, snapshot_id):
    return (snapshots.dataset_root(source) / "snapshots" / snapshot_id / "manifest.json").is_file()


def local_snapshot(source):
    """Return the pinned snapshot, or the one marked current, when present locally."""
    if has_snapshot(source, PINNED[source]):
        return PINNED[source]
    pointer = snapshots.dataset_root(source) / "current"
    if pointer.is_file():
        snapshot_id = pointer.read_text(encoding="ascii").strip()
        if has_snapshot(source, snapshot_id):
            return snapshot_id
    return None


def acquire(source, module):
    parser = argparse.ArgumentParser(prog=f"real_data {source} acquire")
    module.configure(parser)
    args = parser.parse_args([])
    print(f"{source}: baixando da origem oficial.", flush=True)
    snapshot_id = module.acquire(args)
    if snapshot_id != PINNED[source]:
        print(f"{source}: a origem devolveu o snapshot {snapshot_id[:12]}, diferente do documentado "
              f"({PINNED[source][:12]}). As contagens podem divergir das registradas nos dicionários.",
              flush=True)
    return snapshot_id


def load(source):
    if already_published(source):
        return "preservada"
    module = import_module(f"real_data.{source}")
    snapshot_id = local_snapshot(source)
    if snapshot_id is None:
        if source not in ACQUIRABLE:
            return f"pulada: exige arquivos baixados manualmente ({MANUAL_HELP})"
        snapshot_id = acquire(source, module)
    print(f"{source}: preparando o snapshot {snapshot_id[:12]}.", flush=True)
    module.prepare(snapshot_id)
    if source == "tlc":
        module.publish_postgres(snapshot_id)
    return "carregada"


def main():
    sources = selected_sources()
    domains = list(lab.DOMAINS)
    lab.migrate(domains)
    lab.seed_data(domains, "large", 2026, preserve_existing=True)
    lab.validate()

    results = {}
    for source in sources:
        started = time.monotonic()
        try:
            results[source] = load(source)
        except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
            details = getattr(exc, "stderr", None)
            results[source] = f"falhou: {(details.strip() if details else str(exc))[:300]}"
        print(f"{source}: {results[source]} ({time.monotonic() - started:.0f} s)", flush=True)

    try:
        study = catalog.build()
        results["lab.duckdb"] = (f"{len(study['tables'])} tabelas Parquet"
                                 + (f", {len(study['skipped'])} sem snapshot" if study["skipped"] else ""))
    except Exception as exc:  # the study file must not hide the PostgreSQL summary
        results["lab.duckdb"] = f"falhou: {str(exc)[:300]}"

    print("\nResumo das fontes reais:")
    for source, result in results.items():
        print(f"  {source:<11} {result}")
    failed = [source for source, result in results.items() if result.startswith("falhou")]
    if failed:
        sys.exit(f"Domínios sintéticos prontos; fontes reais com falha: {', '.join(failed)}. "
                 "Rode `docker compose up bootstrap` de novo para tentar outra vez.")
    print("PostgreSQL pronto.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        details = getattr(exc, "stderr", None)
        sys.exit(f"Falha na carga do laboratório: {details.strip() if details else exc}")
