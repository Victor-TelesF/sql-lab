"""Transactional publication of a real release in its own PostgreSQL schema."""

import json

import lab


def query(sql):
    return lab.psql(sql, capture=True).stdout.strip()


def published(schema):
    return json.loads(query(f"SELECT manifest::text FROM {schema}.dataset WHERE singleton;"))


def _candidate(relation, columns, rows):
    column_list = ", ".join(columns)
    payload = "\n".join("\t".join(lab.copy_value(value) for value in row) for row in rows)
    return rf"""CREATE TEMP TABLE incoming (LIKE {relation} INCLUDING CONSTRAINTS) ON COMMIT DROP;
COPY incoming ({column_list}) FROM STDIN;
{payload}
\.
"""


def _compare(relation, columns):
    projection = ", ".join(columns)
    return f"""DO $$ BEGIN
    IF EXISTS (
        (SELECT {projection} FROM incoming EXCEPT ALL SELECT {projection} FROM {relation})
        UNION ALL
        (SELECT {projection} FROM {relation} EXCEPT ALL SELECT {projection} FROM incoming)
    ) THEN
        RAISE EXCEPTION 'Dados publicados divergem do snapshot';
    END IF;
END $$;"""


def verify_rows(schema, table, columns, rows):
    relation = f"{schema}.{table}"
    query(f"""BEGIN ISOLATION LEVEL REPEATABLE READ;
{_candidate(relation, columns, rows)}
{_compare(relation, columns)}
ROLLBACK;
""")


def publish(schema, table, structure, columns, rows, snapshot, statistics):
    size = len(rows)
    if size == 0:
        raise ValueError("A carga candidata está vazia.")
    snapshot_id = lab.quote(snapshot.id)
    manifest = lab.quote(json.dumps(dict(snapshot.manifest, statistics=statistics), ensure_ascii=False))
    relation = f"{schema}.{table}"
    column_list = ", ".join(columns)
    query(rf"""BEGIN;
SELECT pg_advisory_xact_lock(hashtextextended('sql-lab:{schema}', 0));
CREATE SCHEMA IF NOT EXISTS {schema};
CREATE TABLE IF NOT EXISTS {schema}.dataset (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    snapshot_id text NOT NULL,
    manifest jsonb NOT NULL,
    published_at timestamptz NOT NULL DEFAULT now()
);
{structure}
{_candidate(relation, columns, rows)}
SELECT EXISTS (SELECT FROM {schema}.dataset WHERE snapshot_id={snapshot_id}) AS unchanged \gset
\if :unchanged
{_compare(relation, columns)}
\else
TRUNCATE {relation};
INSERT INTO {relation} ({column_list}) SELECT {column_list} FROM incoming;
DO $$ BEGIN
    IF (SELECT count(*) FROM {relation}) <> {size} THEN
        RAISE EXCEPTION 'Contagem de publicação divergente';
    END IF;
END $$;
INSERT INTO {schema}.dataset (snapshot_id, manifest) VALUES ({snapshot_id}, {manifest}::jsonb)
ON CONFLICT (singleton) DO UPDATE
SET snapshot_id=excluded.snapshot_id, manifest=excluded.manifest, published_at=now();
ANALYZE {relation};
\endif
COMMIT;
""")
    return dict(snapshot_id=snapshot.id, **statistics)
