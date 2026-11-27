#!/usr/bin/env python3
"""Local PostgreSQL lab. Python standard library + Docker Compose only."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from seeds.common import SCALES
from seeds.registry import DOMAINS

ROOT = Path(__file__).resolve().parent
LOCK = 72640511
PSQL_SHELL = 'exec psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"'


def compose(*args, **kwargs):
    return subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True, **kwargs)


def psql(sql=None, *, file=None, capture=False, interactive=False):
    args = ["exec"] + ([] if interactive else ["-T"])
    args += ["postgres", "sh", "-c", PSQL_SHELL, "psql"]
    if not interactive:
        args += ["-q", "-t", "-A"]
    return compose(*args, input=sql, stdin=file, text=True, encoding="utf-8", capture_output=capture)


def quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def migrations():
    files = []
    for domain in DOMAINS:
        paths = sorted((ROOT / "domains" / domain / "migrations").glob("[0-9]*.sql"))
        if not paths:
            raise ValueError(f"Domínio sem migrations: {domain}")
        files.extend(paths)
    return files


def migrate():
    parts = [f"BEGIN; SELECT pg_advisory_xact_lock({LOCK});",
             "CREATE SCHEMA IF NOT EXISTS lab;",
             "CREATE TABLE IF NOT EXISTS lab.migrations (name text PRIMARY KEY, checksum text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now());",
             "CREATE TABLE IF NOT EXISTS lab.dataset (id integer PRIMARY KEY CHECK (id = 1), manifest jsonb NOT NULL, loaded_at timestamptz NOT NULL DEFAULT now());"]
    for path in migrations():
        name = quote(path.relative_to(ROOT).as_posix())
        checksum = quote(hashlib.sha256(path.read_bytes()).hexdigest())
        parts.append(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM lab.migrations WHERE name={name} AND checksum<>{checksum}) THEN RAISE EXCEPTION 'Migration aplicada foi alterada: %', {name}; END IF; END $$;")
        parts.append(f"SELECT NOT EXISTS (SELECT 1 FROM lab.migrations WHERE name={name}) AS apply_migration \\gset\n\\if :apply_migration")
        parts += [path.read_text(encoding="utf-8"), f"INSERT INTO lab.migrations(name,checksum) VALUES ({name},{checksum});", "\\endif"]
    parts.append("COMMIT;")
    psql("\n".join(parts))
    print("Migrations verificadas e aplicadas.")


def manifest(scale, seed):
    fingerprint = hashlib.sha256()
    for path in sorted((ROOT / "seeds").glob("*.py")):
        fingerprint.update(path.name.encode())
        fingerprint.update(path.read_bytes())
    return {"version": 1, "scale": scale, "seed": seed, "dimensions": SCALES[scale], "generator_sha256": fingerprint.hexdigest()}


def copy_value(value):
    if value is None:
        return r"\N"
    return str(value).replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def seed_data(scale, seed, replace=False):
    config = SCALES[scale]
    payload = quote(json.dumps(manifest(scale, seed), sort_keys=True))
    names = [f"{domain}.{table}" for domain, tables in DOMAINS.items() for table in tables]
    # Build on disk: bounded memory even at the large scale; no generated data in Git.
    (ROOT / ".work").mkdir(exist_ok=True)
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8", newline="\n", dir=ROOT / ".work") as stream:
        stream.write(f"BEGIN; SELECT pg_advisory_xact_lock({LOCK});\n")
        if replace:
            stream.write(f"TRUNCATE {', '.join(names)}, lab.dataset;\n")
        stream.write(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM lab.dataset WHERE manifest<>{payload}::jsonb) THEN RAISE EXCEPTION 'Dataset diferente; use seed --replace explicitamente.'; END IF; END $$;\n")
        stream.write("SELECT NOT EXISTS (SELECT 1 FROM lab.dataset) AS load_dataset \\gset\n\\if :load_dataset\n\\else\nCOMMIT;\n\\quit\n\\endif\n")
        for name in names:
            stream.write(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM {name}) THEN RAISE EXCEPTION 'Tabela não vazia sem manifesto: {name}'; END IF; END $$;\n")
        for domain, tables in DOMAINS.items():
            for table, generate in tables.items():
                stream.write(f"COPY {domain}.{table} FROM STDIN;\n")
                for row in generate(seed, config):
                    stream.write("\t".join(copy_value(value) for value in row) + "\n")
                stream.write("\\.\n")
        stream.write(f"INSERT INTO lab.dataset(id,manifest) VALUES (1,{payload}::jsonb);\nCOMMIT;\n")
        stream.seek(0)
        psql(file=stream)
    psql("\n".join(f"ANALYZE {name};" for name in names))
    print(f"Dataset pronto: {scale}, seed={seed}. Repetir a mesma configuração preserva os dados.")


def validate():
    psql((ROOT / "validation" / "integrity.sql").read_text(encoding="utf-8"))
    print("Integridade e cenários do laboratório: OK. Isso não corrige suas respostas.")


def main():
    parser = argparse.ArgumentParser(description="SQL Lab — PostgreSQL investigativo")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("up", "seed"):
        p = sub.add_parser(command)
        p.add_argument("--scale", choices=SCALES, default="small")
        p.add_argument("--seed", type=int, default=2026)
        if command == "seed":
            p.add_argument("--replace", action="store_true", help="Substitui os dados dos domínios registrados, mantendo suas tabelas e índices.")
    for command in ("migrate", "validate", "sql", "status", "down"):
        sub.add_parser(command)
    p = sub.add_parser("run")
    p.add_argument("file", type=Path)
    args = parser.parse_args()
    if args.command == "up":
        compose("up", "-d", "--wait", "--wait-timeout", "90")
        migrate()
        seed_data(args.scale, args.seed)
        validate()
    elif args.command == "migrate":
        migrate()
    elif args.command == "seed":
        migrate()
        seed_data(args.scale, args.seed, args.replace)
    elif args.command == "validate":
        validate()
    elif args.command == "sql":
        psql(interactive=True)
    elif args.command == "run":
        psql(args.file.read_text(encoding="utf-8"))
    elif args.command == "status":
        compose("ps")
        psql("SELECT jsonb_pretty(manifest) FROM lab.dataset;")
    else:
        compose("down")  # Deliberately no volume deletion command.


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, OSError, ValueError) as exc:
        print(f"Falha: {exc}", file=sys.stderr)
        sys.exit(1)
