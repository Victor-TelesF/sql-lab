"""Restore the PostgreSQL study database from its local releases."""

from importlib import import_module
import subprocess
import sys

import lab
from real_data import postgres, snapshots


# Catalogue releases used to populate a new PostgreSQL volume.
POSTGRES_RELEASES = {
    "comcat": "191117a0922f17a785cb7e97448f7554a5a181b49bf27964cd933e49fadad6ca",
    "argo": "9733d83cbc691d8d73d80746f0b79cfe80dffefdd0b00645c3a914bb712be575",
    "eia930": "5555fe3e0e18821f4843c206bb8cb89a419b222f6b2ff2ec6e137380c7ff8d1f",
    "sec": "9285be6aea5405132c6ca542eafb80c8f32c968822d3e0607918b4e6e54d4c76",
    "ghcn": "9ea97bd6ba8ef319715a1be4496235f6e98337eac476e019ae76ff00ba5e17e4",
    "bea": "82c954b0f80d8e4f31130a215aa549889813df15800a987b9d3cd1be536e4ca2",
    "exoplanets": "08d1d4407b6c3cc4d78bd2c177666deedd2ef0e0304b96201ec7a442ac8a125b",
    "world_bank": "d256702cdca8596f35caf05dbb1321016e192f23763f2f2b623592400ffab021",
    "mrts": "1ee7489b498041a765183685682c2e0693b9c6d11309b6e77b922dc186630fd8",
    "m3": "2d6cf8a057da29285769ad8cdbecc3e3b16a1398d32bacb509844ad311011d3c",
    "bls_cpi": "2d78ec86e4f2f6bb036e176a32fc71d3c2af9676b5be80d8fd67124bf0eec23e",
    "nhtsa": "8aa8bf150c46773ce9507776679b0981e5dcd1cfd40d2addc1cd5a6387e88c22",
}


def already_published(source):
    return postgres.query(rf"""
SELECT to_regclass('{source}.dataset') IS NOT NULL AS has_manifest \gset
\if :has_manifest
SELECT EXISTS (SELECT FROM {source}.dataset WHERE singleton);
\else
SELECT false;
\endif
""") == "t"


def main():
    domains = list(lab.DOMAINS)
    lab.migrate(domains)
    lab.seed_data(domains, "large", 2026, preserve_existing=True)
    lab.validate()

    for source, snapshot_id in POSTGRES_RELEASES.items():
        if already_published(source):
            print(f"{source}: publicação existente preservada.")
            continue
        manifest = snapshots.dataset_root(source) / "snapshots" / snapshot_id / "manifest.json"
        if not manifest.is_file():
            raise ValueError(f"{source}: snapshot {snapshot_id} ausente. Confira o diretório de dados montado.")
        print(f"{source}: preparando o snapshot {snapshot_id}.")
        module = import_module(f"real_data.{source}")
        module.prepare(snapshot_id)

    print("PostgreSQL pronto com os domínios sintéticos e os recortes reais.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        details = getattr(exc, "stderr", None)
        sys.exit(f"Falha na carga do laboratório: {details.strip() if details else exc}")
