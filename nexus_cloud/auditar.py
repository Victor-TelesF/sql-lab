#!/usr/bin/env python
"""Auditoria somente de leitura. Evidências JSON e consultas SQL inspecionáveis."""
from __future__ import annotations

import argparse
from datetime import date
import json
import os
from pathlib import Path

import psycopg
from psycopg import sql

try:
    from .popular import COLUMNS, digest, inspect, write_state
except ImportError:
    from popular import COLUMNS, digest, inspect, write_state


SQL_PATH = Path(__file__).with_name('auditoria.sql')


def read_rows(conn):
    return {table: conn.execute(sql.SQL('SELECT {} FROM serv.{} ORDER BY id').format(
        sql.SQL(', ').join(map(sql.Identifier, names)), sql.Identifier(table))).fetchall()
        for table, names in COLUMNS.items()}


def sequence_state(conn):
    result = {}
    for table in COLUMNS:
        sequence = conn.execute('SELECT pg_get_serial_sequence(%s, %s)', (f'serv.{table}', 'id')).fetchone()[0]
        schema, name = sequence.split('.')
        state = conn.execute(sql.SQL('SELECT last_value, is_called FROM {}.{}').format(
            sql.Identifier(schema), sql.Identifier(name))).fetchone()
        settings = conn.execute('''SELECT seqstart, seqincrement, seqmin, seqmax, seqcache, seqcycle
            FROM pg_sequence WHERE seqrelid = %s::regclass''', (sequence,)).fetchone()
        # Não chamar nextval(): a auditoria jamais consome identidades.
        next_value = state[0] + settings[1] if state[1] else state[0]
        collision = conn.execute(sql.SQL('SELECT EXISTS(SELECT 1 FROM serv.{} WHERE id=%s)').format(
            sql.Identifier(table)), (next_value,)).fetchone()[0]
        result[table] = dict(sequence=sequence, last_value=state[0], is_called=state[1],
                             settings=settings, next_value=next_value, next_collision=collision)
    return result


def signature(conn):
    rows = read_rows(conn)
    return dict(data_digest=digest(rows), table_digests={t: digest(r) for t, r in rows.items()},
                counts={t: len(r) for t, r in rows.items()}, schema_digest=digest(inspect(conn)),
                sequences=sequence_state(conn))


def audit(conn, as_of=None):
    as_of = as_of or conn.execute('SELECT CURRENT_DATE').fetchone()[0]
    catalog = inspect(conn)
    checks, queries, profiles = {}, {}, {}

    def check(name, statement, params=()):
        checks[name] = conn.execute(statement, params).fetchone()[0]
        queries[name] = dict(sql=statement.as_string(conn) if hasattr(statement, 'as_string') else statement,
                             params=params)

    for table, names in COLUMNS.items():
        relation = sql.Identifier('serv', table)
        columns = [r for r in catalog['columns'] if r[0] == table]
        count = conn.execute(sql.SQL('SELECT count(*) FROM {}').format(relation)).fetchone()[0]
        profiles[table] = dict(count=count, columns={})
        for meta in columns:
            name, kind = meta[1:3]
            field = sql.Identifier(name)
            nulls, distinct = conn.execute(sql.SQL('SELECT count(*) FILTER (WHERE {} IS NULL), count(DISTINCT {}) FROM {}').format(
                field, field, relation)).fetchone()
            profile = dict(type=kind, nulls=nulls, distinct=distinct)
            if kind != 'boolean':
                profile['min'], profile['max'] = conn.execute(sql.SQL('SELECT min({}), max({}) FROM {}').format(
                    field, field, relation)).fetchone()
            if kind == 'numeric':
                profile['quantiles'] = conn.execute(sql.SQL('SELECT percentile_disc(ARRAY[0.05,0.5,0.95]) WITHIN GROUP(ORDER BY {}) FROM {}').format(field, relation)).fetchone()[0]
            if name in ('setor', 'cidade', 'estado', 'categoria', 'status', 'regiao', 'capacidade_gb', 'ativo'):
                profile['distribution'] = conn.execute(sql.SQL('SELECT {}, count(*) FROM {} GROUP BY {} ORDER BY count(*) DESC, {}').format(
                    field, relation, field, field)).fetchall()
            if kind == 'date':
                profile['months'] = conn.execute(sql.SQL("SELECT to_char({}, 'YYYY-MM'), count(*) FROM {} WHERE {} IS NOT NULL GROUP BY 1 ORDER BY 1").format(
                    field, relation, field)).fetchall()
            profiles[table]['columns'][name] = profile
            if meta[3] == 'NO':
                check(f'{table}.{name}.required', sql.SQL('SELECT count(*) FROM {} WHERE {} IS NULL').format(relation, field))
            if kind == 'character varying':
                check(f'{table}.{name}.blank_or_spaces', sql.SQL("SELECT count(*) FROM {} WHERE btrim({}) = '' OR {} <> btrim({})").format(relation, field, field, field))
                check(f'{table}.{name}.artificial', sql.SQL("SELECT count(*) FROM {} WHERE {} ~* %s").format(relation, field),
                      (r'\[[0-9a-f]{8,}\]|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{23,}|[[:space:]][0-9]{4}([[:space:]]|$)|-[0-9a-f]{10}$',))
            if kind == 'numeric':
                check(f'{table}.{name}.precision', sql.SQL("SELECT count(*) FROM {} WHERE {}::text IN ('NaN','Infinity','-Infinity') OR {} <> round({}, 2)").format(relation, field, field, field))
        fields = sql.SQL(', ').join(map(sql.Identifier, names[1:]))
        check(f'{table}.duplicate_non_pk', sql.SQL('SELECT coalesce(sum(n-1),0)::bigint FROM (SELECT count(*) n FROM {} GROUP BY {} HAVING count(*)>1) d').format(relation, fields))
        if table in ('clientes', 'servico', 'servidores'):
            check(f'{table}.duplicate_normalized_name', sql.SQL("SELECT coalesce(sum(n-1),0)::bigint FROM (SELECT count(*) n FROM {} GROUP BY lower(regexp_replace(btrim({}), '\\s+', ' ', 'g')) HAVING count(*)>1) d").format(relation, sql.Identifier(names[1])))

    # Verifica TODAS as constraints declaradas no catálogo, sem removê-las.
    definitions = conn.execute('''SELECT r.relname, c.conname, c.contype, c.convalidated,
        pg_get_expr(c.conbin, c.conrelid),
        ARRAY(SELECT a.attname FROM unnest(c.conkey) WITH ORDINALITY k(num, pos)
              JOIN pg_attribute a ON a.attrelid=c.conrelid AND a.attnum=k.num ORDER BY k.pos),
        pn.nspname, p.relname,
        ARRAY(SELECT a.attname FROM unnest(c.confkey) WITH ORDINALITY k(num, pos)
              JOIN pg_attribute a ON a.attrelid=c.confrelid AND a.attnum=k.num ORDER BY k.pos)
        FROM pg_constraint c JOIN pg_class r ON r.oid=c.conrelid
        JOIN pg_namespace n ON n.oid=r.relnamespace
        LEFT JOIN pg_class p ON p.oid=c.confrelid LEFT JOIN pg_namespace pn ON pn.oid=p.relnamespace
        WHERE n.nspname='serv' ORDER BY r.relname,c.conname''').fetchall()
    for table, name, kind, validated, expression, fields, pschema, parent, pfields in definitions:
        relation = sql.Identifier('serv', table)
        checks[f'{table}.{name}.not_validated'] = int(not validated)
        if kind == 'c':
            check(f'{table}.{name}.check', sql.SQL('SELECT count(*) FROM {} WHERE NOT ({})').format(relation, sql.SQL(expression)))
        elif kind in ('p', 'u'):
            selected = sql.SQL(', ').join(map(sql.Identifier, fields))
            notnull = sql.SQL(' AND ').join(sql.SQL('{} IS NOT NULL').format(sql.Identifier(f)) for f in fields)
            check(f'{table}.{name}.duplicates', sql.SQL('SELECT coalesce(sum(n-1),0)::bigint FROM (SELECT count(*) n FROM {} WHERE {} GROUP BY {} HAVING count(*)>1) d').format(relation, notnull, selected))
        elif kind == 'f':
            join = sql.SQL(' AND ').join(sql.SQL('c.{} = p.{}').format(sql.Identifier(a),sql.Identifier(b)) for a,b in zip(fields,pfields))
            notnull = sql.SQL(' AND ').join(sql.SQL('c.{} IS NOT NULL').format(sql.Identifier(f)) for f in fields)
            check(f'{table}.{name}.orphans', sql.SQL('SELECT count(*) FROM {} c WHERE {} AND NOT EXISTS(SELECT 1 FROM {} p WHERE {})').format(relation, notnull, sql.Identifier(pschema,parent),join))

    for statement in SQL_PATH.read_text().split(';'):
        if not statement.strip():
            continue
        cursor = conn.execute(statement, {'as_of': as_of})
        for name, violations in cursor.fetchall():
            checks[name] = violations
            queries[name] = dict(sql=statement.strip(), params={'as_of': as_of})

    joins = conn.execute('''SELECT count(*), count(DISTINCT p.id), coalesce(sum(p.valor),0)
        FROM serv.pagamentos p JOIN serv.contratos c ON c.id=p.id_contrato
        JOIN serv.clientes cl ON cl.id=c.id_cliente JOIN serv.servico s ON s.id=c.id_servico''').fetchone()
    financial_total = conn.execute('SELECT coalesce(sum(valor),0) FROM serv.pagamentos').fetchone()[0]
    checks['join.payment_rows_lost_or_multiplied'] = abs(profiles['pagamentos']['count'] - joins[0])
    checks['join.payment_duplicates'] = abs(joins[0] - joins[1])
    checks['join.financial_difference'] = abs(financial_total - joins[2])
    sequences = sequence_state(conn)
    for table, state in sequences.items():
        checks[f'{table}.next_identity_collision'] = int(state['next_collision'])
    return dict(as_of=as_of, counts={t:p['count'] for t,p in profiles.items()}, catalog=catalog,
                profiles=profiles, checks=checks, violations={k:v for k,v in checks.items() if v},
                queries=queries, join=dict(rows=joins[0], unique_payments=joins[1], total=joins[2]),
                sequences=sequences, signature=signature(conn))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of',type=date.fromisoformat)
    parser.add_argument('--output',type=Path,default=Path('.nexus-seed/auditoria.json'))
    args=parser.parse_args()
    with psycopg.connect(os.environ.get('DATABASE_URL',''),connect_timeout=10) as conn:
        conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        conn.execute("SET LOCAL TIME ZONE 'America/Fortaleza'")
        result=audit(conn,args.as_of)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    write_state(args.output,result)
    print(json.dumps({'counts':result['counts'],'violations':result['violations'],'checks':len(result['checks']),
                      'output':str(args.output)},ensure_ascii=False,default=str))
    return int(bool(result['violations']))


if __name__=='__main__':
    raise SystemExit(main())
