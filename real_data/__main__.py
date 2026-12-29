"""Run source-specific acquisition, publication and offline validation."""

import argparse
from importlib import import_module
import json
import subprocess
import sys


SOURCES = (
    "comcat_full", "tlc", "argo", "eia930", "sdss", "gaia", "sec", "ris",
    "ghcn_br", "bts", "cms", "faf", "opsd", "bea", "exoplanets", "world_bank", "mrts_full", "m3", "icoads", "bls_cpi", "nhtsa",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_subparsers(dest="source", required=True)
    catalog = sources.add_parser("catalog", help="gera data/lab.duckdb com as fontes em Parquet")
    catalog.add_argument("--path", help="destino do arquivo DuckDB")
    catalog.set_defaults(action=lambda args: import_module("real_data.catalog").build(args.path))
    for name in SOURCES:
        source = import_module(f"real_data.{name}")
        commands = sources.add_parser(name).add_subparsers(dest="command", required=True)
        acquisition = commands.add_parser("acquire")
        source.configure(acquisition)
        acquisition.set_defaults(action=source.acquire)
        preparation = commands.add_parser("prepare")
        preparation.add_argument("snapshot")
        preparation.set_defaults(action=lambda args, module=source: module.prepare(args.snapshot))
        validation = commands.add_parser("validate")
        validation.set_defaults(action=lambda args, module=source: module.validate())
    args = parser.parse_args()
    try:
        result = args.action(args)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        message = getattr(exc, "stderr", None)
        print(f"Falha em {args.source}: {message.strip() if message else exc}", file=sys.stderr)
        return 1
    print(result if isinstance(result, str) else json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
