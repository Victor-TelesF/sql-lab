#!/usr/bin/env python3
"""Local PostgreSQL lab. Python standard library + Docker Compose only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from seeds.registry import DOMAINS

ROOT = Path(__file__).resolve().parent
LOCK = 72640511
PSQL_SHELL = 'exec psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"'


def compose(*args, **kwargs):
    return subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True, **kwargs)


def start_postgres():
    compose("up", "-d", "--wait", "--wait-timeout", "90", "postgres")


def psql_command(interactive=False):
    if os.environ.get("SQL_LAB_PSQL_DIRECT") == "1":
        args = ["psql", "-X", "-v", "ON_ERROR_STOP=1"]
    else:
        args = ["docker", "compose", "exec"] + ([] if interactive else ["-T"])
        args += ["postgres", "sh", "-c", PSQL_SHELL, "psql"]
    if not interactive:
        args += ["-q", "-t", "-A"]
    return args


def psql(sql=None, *, capture=False, interactive=False, stdin=None):
    return subprocess.run(psql_command(interactive), cwd=ROOT, check=True,
                          input=sql, stdin=stdin, text=True, encoding="utf-8", capture_output=capture)


def quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def migrations(domains):
    files = sorted((ROOT / "migrations").glob("[0-9]*.sql"))
    for domain in domains:
        paths = sorted((ROOT / "domains" / domain / "migrations").glob("[0-9]*.sql"))
        if not paths:
            raise ValueError(f"Domínio sem migrations: {domain}")
        files.extend(paths)
    return files


def migrate(domains):
    parts = [f"BEGIN; SELECT pg_advisory_xact_lock({LOCK});",
             "CREATE SCHEMA IF NOT EXISTS lab;",
             "CREATE TABLE IF NOT EXISTS lab.migrations (name text PRIMARY KEY, checksum text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now());"]
    for path in migrations(domains):
        name = quote(path.relative_to(ROOT).as_posix())
        checksum = quote(hashlib.sha256(path.read_bytes()).hexdigest())
        parts.append(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM lab.migrations WHERE name={name} AND checksum<>{checksum}) THEN RAISE EXCEPTION 'Migration aplicada foi alterada: %', {name}; END IF; END $$;")
        parts.append(f"SELECT NOT EXISTS (SELECT 1 FROM lab.migrations WHERE name={name}) AS apply_migration \\gset\n\\if :apply_migration")
        parts += [path.read_text(encoding="utf-8"), f"INSERT INTO lab.migrations(name,checksum) VALUES ({name},{checksum});", "\\endif"]
    parts.append("COMMIT;")
    psql("\n".join(parts))
    print("Migrations verificadas e aplicadas.")


def manifest(domain, scale, seed):
    fingerprint = hashlib.sha256()
    for path in (ROOT / "seeds/common.py", Path(DOMAINS[domain].__file__)):
        fingerprint.update(path.name.encode())
        fingerprint.update(path.read_bytes())
    module = DOMAINS[domain]
    return {"version": getattr(module, "VERSION", 2), "scale": scale, "seed": seed,
            "dimensions": module.SCALES[scale], "generator_sha256": fingerprint.hexdigest()}


def copy_value(value):
    if value is None:
        return r"\N"
    return str(value).replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def manifest_guard(domain, payload):
    return f"""DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM lab.dataset WHERE domain={quote(domain)} AND manifest<>{payload}::jsonb)
        THEN RAISE EXCEPTION 'Dataset diferente em {domain}; use seed --replace explicitamente.';
        END IF;
    END $$;"""


def write_domain(stream, domain, seed, scale, payload, replace):
    tables = DOMAINS[domain].TABLES
    names = [f"{domain}.{table}" for table in tables]
    if replace:
        stream.write(f"TRUNCATE {', '.join(names)};\n")
        stream.write(f"DELETE FROM lab.dataset WHERE domain={quote(domain)};\n")
    else:
        for name in names:
            stream.write(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM {name}) THEN RAISE EXCEPTION 'Tabela não vazia sem manifesto: {name}'; END IF; END $$;\n")
    for table, (generate, columns) in tables.items():
        stream.write(f"COPY {domain}.{table} ({columns}) FROM STDIN;\n")
        for row in generate(seed, DOMAINS[domain].SCALES[scale]):
            stream.write("\t".join(copy_value(value) for value in row) + "\n")
        stream.write("\\.\n")
    stream.write(f"INSERT INTO lab.dataset(domain,manifest) VALUES ({quote(domain)},{payload}::jsonb);\n")
    for name in names:
        stream.write(f"ANALYZE {name};\n")


def seed_data(domains, scale, seed, replace=False, *, preserve_existing=False):
    payloads = {d: quote(json.dumps(manifest(d, scale, seed))) for d in domains}
    command = psql_command()
    # Keep a single PostgreSQL session from the manifest decision through COMMIT.
    # psql reports missing domains before Python starts any of their generators.
    with subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as session:
        stream = session.stdin
        try:
            stream.write(f"BEGIN; DO $$ BEGIN PERFORM pg_advisory_xact_lock({LOCK}); END $$;\n")
            if replace:
                needed = domains
            else:
                if not preserve_existing:
                    for d, payload in payloads.items():
                        stream.write(manifest_guard(d, payload) + "\n")
                candidates = ", ".join(f"({quote(d)}, {i})" for i, d in enumerate(domains))
                stream.write(f"""SELECT COALESCE(json_agg(domain ORDER BY position), '[]')
                    FROM (VALUES {candidates}) selected(domain, position)
                    WHERE NOT EXISTS (SELECT FROM lab.dataset d WHERE d.domain=selected.domain);\n""")
                stream.flush()
                response = session.stdout.readline()
                if not response:
                    raise ValueError("A sessão de carga terminou antes de verificar os manifestos.")
                needed = json.loads(response)

            for d in needed:
                write_domain(stream, d, seed, scale, payloads[d], replace)
            stream.write("COMMIT;\n")
        finally:
            # EOF before COMMIT also rolls back a Python-side generation failure.
            stream.close()
        if session.wait():
            raise subprocess.CalledProcessError(session.returncode, command)
    if needed:
        print(f"Carga pronta para {', '.join(needed)}: {scale}, seed={seed}.")
    else:
        print("Carga já instalada para " + ", ".join(domains) + ".")


def validate(domain=None):
    selected = domain or "all"
    checks = (ROOT / "validation/integrity.sql").read_text(encoding="utf-8")
    psql(f"\\set lab_domain {selected}\n{checks}")
    print(f"Integridade e cenários de {domain or ', '.join(DOMAINS)}: OK.")


def main():
    parser = argparse.ArgumentParser(description="SQL Lab — PostgreSQL investigativo")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("up", "seed", "migrate", "validate", "status"):
        p = sub.add_parser(command)
        p.add_argument("--domain", choices=DOMAINS, help="Seleciona um domínio. O padrão inclui todos.")
        if command in ("up", "seed"):
            p.add_argument("--scale", choices=("small", "medium", "large"), default="small")
            p.add_argument("--seed", type=int, default=2026)
        if command == "seed":
            p.add_argument("--replace", action="store_true", help="Substitui os dados dos domínios selecionados.")
    for command in ("sql", "down"):
        sub.add_parser(command)
    p = sub.add_parser("run")
    p.add_argument("file", type=Path)
    args = parser.parse_args()
    if args.command in ("up", "seed", "migrate", "validate", "status"):
        domains = [args.domain] if args.domain else list(DOMAINS)
    if args.command == "up":
        start_postgres()
    if args.command in ("up", "migrate", "seed"):
        migrate(domains)
    if args.command in ("up", "seed"):
        seed_data(domains, args.scale, args.seed, getattr(args, "replace", False))
    if args.command in ("up", "validate"):
        validate(args.domain)
    elif args.command == "sql":
        psql(interactive=True)
    elif args.command == "run":
        psql(args.file.read_text(encoding="utf-8"))
    elif args.command == "status":
        compose("ps")
        selected = ", ".join(f"({quote(d)})" for d in domains)
        psql(f"""SELECT to_regclass('lab.dataset') IS NOT NULL AS installed \\gset
\\if :installed
SELECT EXISTS (SELECT FROM information_schema.columns WHERE table_schema='lab' AND table_name='dataset' AND column_name='id') AS legacy \\gset
\\if :legacy
\\echo Base com manifesto global. Execute migrate para consultar por domínio.
SELECT manifest FROM lab.dataset;
\\else
SELECT domain, COALESCE(manifest::text, 'sem carga') FROM (VALUES {selected}) selected(domain)
LEFT JOIN lab.dataset USING(domain) ORDER BY domain;
\\endif
\\else
SELECT domain, 'sem carga' FROM (VALUES {selected}) selected(domain);
\\endif""")
    elif args.command == "down":
        compose("down")  # Deliberately no volume deletion command.


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, OSError, ValueError) as exc:
        print(f"Falha: {exc}", file=sys.stderr)
        sys.exit(1)
