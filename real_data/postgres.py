"""Transactional publication of a real release in its own PostgreSQL schema."""

import json

import lab


def query(sql):
    return lab.psql(sql, capture=True).stdout.strip()


def published(schema):
    return json.loads(query(f"SELECT manifest::text FROM {schema}.dataset WHERE singleton;"))


def skip_existing_publication(schema):
    # Check after acquiring the publication lock and creating the manifest table.
    return rf"""
SELECT current_setting('sql_lab.preserve_published', true) IS NOT DISTINCT FROM 'on'
    AND EXISTS (SELECT FROM {schema}.dataset WHERE singleton) AS skip_publication \gset
"""


def _candidate(schema, table, columns, rows):
    column_list = ", ".join(columns)
    payload = "\n".join("\t".join(lab.copy_value(value) for value in row) for row in rows)
    return rf"""CREATE TEMP TABLE incoming_{table} (LIKE {schema}.{table} INCLUDING CONSTRAINTS) ON COMMIT DROP;
COPY incoming_{table} ({column_list}) FROM STDIN;
{payload}
\.
"""


def _compare(schema, tables):
    checks = []
    for table, (columns, _) in tables.items():
        projection = ", ".join(columns)
        incoming, relation = f"incoming_{table}", f"{schema}.{table}"
        checks.append(f"""
    IF EXISTS (
        (SELECT {projection} FROM {incoming} EXCEPT ALL SELECT {projection} FROM {relation})
        UNION ALL
        (SELECT {projection} FROM {relation} EXCEPT ALL SELECT {projection} FROM {incoming})
    ) THEN
        RAISE EXCEPTION 'Dados publicados divergem do snapshot em {relation}';
    END IF;""")
    return f"DO $$ BEGIN {''.join(checks)} END $$;"


def verify_tables(schema, tables):
    staging = "\n".join(_candidate(schema, table, *data) for table, data in tables.items())
    query(f"""BEGIN ISOLATION LEVEL REPEATABLE READ;
{staging}
{_compare(schema, tables)}
ROLLBACK;
""")


def verify_rows(schema, table, columns, rows):
    verify_tables(schema, {table: (columns, rows)})


def publish_tables(schema, structure, tables, snapshot, statistics):
    """Publish tables together, ordered by foreign-key dependencies."""
    if any(not rows for _, rows in tables.values()):
        raise ValueError("A carga candidata está vazia.")
    snapshot_id = lab.quote(snapshot.id)
    manifest = lab.quote(json.dumps(dict(snapshot.manifest, statistics=statistics), ensure_ascii=False))
    relations = ", ".join(f"{schema}.{table}" for table in tables)
    staging = "\n".join(_candidate(schema, table, *data) for table, data in tables.items())
    insertions = []
    counts = []
    for table, (columns, rows) in tables.items():
        relation = f"{schema}.{table}"
        column_list = ", ".join(columns)
        insertions.append(f"INSERT INTO {relation} ({column_list}) SELECT {column_list} FROM incoming_{table};")
        counts.append(f"(SELECT count(*) FROM {relation}) <> {len(rows)}")
    insert = "\n".join(insertions)
    mismatch = " OR ".join(counts)
    analyze = "\n".join(f"ANALYZE {schema}.{table};" for table in tables)
    query(rf"""BEGIN;
SELECT pg_advisory_xact_lock(hashtextextended('sql-lab:{schema}', 0));
CREATE SCHEMA IF NOT EXISTS {schema};
CREATE TABLE IF NOT EXISTS {schema}.dataset (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    snapshot_id text NOT NULL,
    manifest jsonb NOT NULL,
    published_at timestamptz NOT NULL DEFAULT now()
);
{skip_existing_publication(schema)}
\if :skip_publication
\quit
\endif
{structure}
{staging}
SELECT EXISTS (SELECT FROM {schema}.dataset WHERE snapshot_id={snapshot_id}) AS unchanged \gset
\if :unchanged
{_compare(schema, tables)}
\else
TRUNCATE {relations};
{insert}
DO $$ BEGIN
    IF {mismatch} THEN
        RAISE EXCEPTION 'Contagem de publicação divergente';
    END IF;
END $$;
INSERT INTO {schema}.dataset (snapshot_id, manifest) VALUES ({snapshot_id}, {manifest}::jsonb)
ON CONFLICT (singleton) DO UPDATE
SET snapshot_id=excluded.snapshot_id, manifest=excluded.manifest, published_at=now();
{analyze}
\endif
COMMIT;
""")
    return dict(snapshot_id=snapshot.id, **statistics)


def publish(schema, table, structure, columns, rows, snapshot, statistics):
    return publish_tables(schema, structure, {table: (columns, rows)}, snapshot, statistics)
