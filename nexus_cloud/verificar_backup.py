#!/usr/bin/env python
"""Restaura um backup em banco temporário e compara dados, schema e sequências."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import uuid

import psycopg
from psycopg import sql

try:
    from .auditar import signature
    from .popular import LoadError, digest, write_state, inspect
except ImportError:
    from auditar import signature
    from popular import LoadError, digest, write_state, inspect


def file_hash(path):
    result=hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024*1024), b''):
            result.update(chunk)
    return result.hexdigest()


def pg_environment(conn, database):
    env=os.environ.copy()
    env.update(PGHOST=conn.info.host, PGPORT=str(conn.info.port), PGUSER=conn.info.user,
               PGPASSWORD=conn.info.password, PGDATABASE=database)
    # libpq respeita as demais opções de SSL, serviço etc. já presentes no ambiente.
    from psycopg.conninfo import conninfo_to_dict
    params=conninfo_to_dict(conn.info.dsn)
    for name, value in params.items():
        if name not in ('dbname','host','port','user','password'):
            env['PG'+name.upper()]=str(value)
    return env


def verify(path, receipt):
    original_hash=file_hash(path)
    scratch='nexus_audit_restore_'+uuid.uuid4().hex[:16]
    with psycopg.connect(os.environ.get('DATABASE_URL',''),autocommit=True,connect_timeout=10) as admin:
        identity=admin.execute('SELECT current_database(), (SELECT oid FROM pg_database WHERE datname=current_database())').fetchone()
        with admin.transaction():
            admin.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            source=signature(admin)
            source_catalog=inspect(admin)
        created=False
        try:
            admin.execute(sql.SQL('CREATE DATABASE {} TEMPLATE template0').format(sql.Identifier(scratch)))
            created=True
            restored=subprocess.run(['pg_restore','--exit-on-error','--single-transaction','--dbname',scratch,str(path)],
                                    env=pg_environment(admin,scratch),capture_output=True,text=True)
            if restored.returncode:
                raise LoadError('Falha ao restaurar backup no banco temporário; banco original intacto.')
            params=psycopg.conninfo.conninfo_to_dict(admin.info.dsn)
            params['dbname']=scratch
            with psycopg.connect(**params) as check:
                check.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
                actual=signature(check)
                restored_catalog=inspect(check)
            # pg_dump/reparse distribui casts varchar->text sobre os elementos
            # de ARRAY em checks IN. Normalizar só essa transformação conhecida.
            def canonical(catalog):
                catalog=json.loads(json.dumps(catalog,default=str))
                for row in catalog['constraints']:
                    if row[2]=='c':
                        row[3]=re.sub(r"\(ARRAY(\[[^\]]*\])\)::text\[\]",r"ARRAY\1",row[3])
                        row[3]=re.sub(r"\('((?:[^']|'')*)'::character varying\)::text",r"'\1'::character varying",row[3])
                return catalog
            if digest(canonical(source_catalog))!=digest(canonical(restored_catalog)):
                raise LoadError('Estrutura restaurada diverge do banco original.')
            if any(digest(source[k])!=digest(actual[k]) for k in source if k!='schema_digest'):
                raise LoadError('Dados ou sequências restaurados divergem do banco original.')
            if file_hash(path)!=original_hash:
                raise LoadError('Arquivo de backup mudou durante a restauração.')
            result=dict(backup=str(path.resolve()),sha256=original_hash,size=path.stat().st_size,
                        verified_at=datetime.now(timezone.utc).isoformat(),database=list(identity),
                        restore_verified=True,signature=source)
            write_state(receipt,result)
            return result
        finally:
            # Somente o banco isolado criado nesta chamada é removido.
            if created:
                admin.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(scratch)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backup',type=Path)
    parser.add_argument('--receipt',type=Path,required=True)
    args=parser.parse_args()
    try:
        result=verify(args.backup,args.receipt)
    except (LoadError,psycopg.Error,OSError) as exc:
        print(str(exc) if isinstance(exc,LoadError) else type(exc).__name__)
        return 1
    print(json.dumps({k:result[k] for k in ('sha256','size','restore_verified')},ensure_ascii=False))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
