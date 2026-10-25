#!/usr/bin/env python
"""Migração v1->v2 estritamente nominal, com backup restaurado e retomada segura.

Uso: python -m nexus_cloud.corrigir_dados --backup-receipt CAMINHO [--apply]
Sem --apply, apenas verifica as precondições e exibe o plano.
"""
from __future__ import annotations

import argparse
from datetime import date
import fcntl
import json
import os
from pathlib import Path

import psycopg
from psycopg import sql

try:
    from .auditar import audit, read_rows, signature
    from .popular import COLUMNS, VERSION, LoadError, digest, generate, inspect, namespace, write_state
    from .verificar_backup import file_hash
except ImportError:
    from auditar import audit, read_rows, signature
    from popular import COLUMNS, VERSION, LoadError, digest, generate, inspect, namespace, write_state
    from verificar_backup import file_hash


NAME_COLUMNS={'clientes':'nome_empresa', 'servico':'nome_servico', 'servidores':'nome_servidor'}


def check_nominal_change(old, new):
    counts={t:0 for t in COLUMNS}
    for table in COLUMNS:
        if len(old[table])!=len(new[table]):
            raise LoadError('A migração não pode inserir nem excluir registros.')
        for before,after in zip(old[table],new[table]):
            if table in NAME_COLUMNS:
                if (before[0], *before[2:])!=(after[0], *after[2:]):
                    raise LoadError(f'A migração tentou alterar campos não nominais em {table}.')
                counts[table]+=int(before!=after)
            elif before!=after:
                raise LoadError(f'A migração tentou alterar {table}; operação cancelada.')
    return counts


def migrate(args):
    _,tag=namespace(args.dataset)
    path=args.state_dir/f'{tag}.json'
    journal_path=args.state_dir/f'{tag}.migration.json'
    if not path.exists():
        raise LoadError('Manifesto original ausente: não é possível comprovar a origem dos dados.')
    with (args.state_dir/f'{tag}.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        state=json.loads(path.read_text())
        receipt=json.loads(args.backup_receipt.read_text())
        backup=Path(receipt['backup'])
        if not receipt.get('restore_verified') or file_hash(backup)!=receipt['sha256']:
            raise LoadError('Backup sem restauração comprovada ou arquivo alterado.')
        with psycopg.connect(os.environ.get('DATABASE_URL',''),connect_timeout=10) as conn:
            conn.execute("SET LOCAL TIME ZONE 'America/Fortaleza'")
            conn.execute("SET LOCAL lock_timeout='15s'")
            conn.execute('SELECT pg_advisory_xact_lock(736782501)')
            for table in sorted(COLUMNS):
                conn.execute(sql.SQL('LOCK TABLE serv.{} IN SHARE ROW EXCLUSIVE MODE').format(sql.Identifier(table)))
            identity=list(conn.execute('SELECT current_database(), (SELECT oid FROM pg_database WHERE datname=current_database())').fetchone())
            if state['database']!=identity or receipt['database']!=identity or state['dataset']!=args.dataset:
                raise LoadError('Manifesto ou backup pertencem a outro banco/carga.')
            schema=inspect(conn)
            if digest(schema)!=state['schema_digest']:
                raise LoadError('Schema diverge do manifesto original.')
            day=date.fromisoformat(state['as_of'])
            if day>conn.execute('SELECT CURRENT_DATE').fetchone()[0]:
                raise LoadError('Data-base futura.')
            old=read_rows(conn)
            new=generate(state['seed'],day,state['dataset'])
            new_hash=digest(new)
            actual_hash=digest(old)
            if state['version']==VERSION and actual_hash==state['plan_digest']==new_hash:
                return dict(counts={t:0 for t in COLUMNS},already_applied=True)
            journal=json.loads(journal_path.read_text()) if journal_path.exists() else None
            if journal and actual_hash==new_hash and journal['new_state']['plan_digest']==new_hash:
                if journal['old_state']!=state or journal['backup_sha256']!=receipt['sha256']:
                    raise LoadError('Diário de retomada diverge do manifesto/backup.')
                # Recuperação de queda ocorrida depois do commit e antes do manifesto.
                if args.apply:
                    write_state(path,journal['new_state'])
                return dict(counts={t:0 for t in COLUMNS},recovered=True)
            if state['version']!=1 or actual_hash!=state['plan_digest']:
                raise LoadError('Registros não correspondem integralmente à carga v1; nenhuma sobrescrita realizada.')
            if digest(signature(conn))!=digest(receipt['signature']):
                raise LoadError('O banco mudou desde o backup verificado; gere e verifique outro backup.')
            counts=check_nominal_change(old,new)
            if not args.apply:
                return dict(counts=counts,applied=False)
            new_state=dict(state,version=VERSION,plan_digest=new_hash)
            journal=dict(old_state=state,new_state=new_state,counts=counts,backup_sha256=receipt['sha256'])
            # O manifesto v1 continua intacto até depois do commit. Diário permite retomada.
            write_state(journal_path,journal)
            before=audit(conn,day)
            for table,name in NAME_COLUMNS.items():
                updates=[(after[1],before[0],before[1]) for before,after in zip(old[table],new[table]) if before!=after]
                if updates:
                    with conn.cursor() as cursor:
                        cursor.executemany(sql.SQL('UPDATE serv.{} SET {}=%s WHERE id=%s AND {}=%s').format(
                            sql.Identifier(table),sql.Identifier(name),sql.Identifier(name)),updates)
                        if cursor.rowcount!=counts[table]:
                            raise LoadError(f'Contagem de atualizações diverge em {table}.')
            conn.execute('SET CONSTRAINTS ALL IMMEDIATE')
            after=audit(conn,day)
            if digest(read_rows(conn))!=new_hash or after['violations']:
                raise LoadError('A validação pós-correção falhou; transação revertida.')
            if before['sequences']!=after['sequences'] or before['catalog']!=after['catalog']:
                raise LoadError('Estrutura ou sequências alteradas; transação revertida.')
            conn.commit()
            write_state(path,new_state)
            write_state(args.state_dir/'auditoria-depois.json',after)
            result=dict(counts=counts,applied=True,checks=len(after['checks']),violations=after['violations'],
                        before_digest=actual_hash,after_digest=new_hash,backup_sha256=receipt['sha256'])
            write_state(args.state_dir/'correcao.json',result)
            return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset',default='nexus-cloud-v1')
    parser.add_argument('--state-dir',type=Path,default=Path(__file__).resolve().parents[1]/'.nexus-seed')
    parser.add_argument('--backup-receipt',type=Path,required=True)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    try:
        print(json.dumps(migrate(args),ensure_ascii=False,default=str))
        return 0
    except (LoadError,psycopg.Error,OSError,ValueError,KeyError) as exc:
        print('Correção interrompida: '+(str(exc) if isinstance(exc,LoadError) else type(exc).__name__))
        return 1


if __name__=='__main__':
    raise SystemExit(main())
