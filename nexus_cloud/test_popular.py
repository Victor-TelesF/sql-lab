"""Verificação: uv run python -m unittest nexus_cloud.test_popular -v.

Os testes PostgreSQL criam um banco isolado e removem somente esse banco.
O banco original é usado apenas para abrir a conexão administrativa.
"""

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid
import os
import unittest

import psycopg
from psycopg import sql

from nexus_cloud.popular import ARTIFICIAL_TEXT, COLUMNS, COUNTS, LoadError, digest, generate, inspect, load, validate
from nexus_cloud.auditar import audit, signature
from nexus_cloud.corrigir_dados import check_nominal_change
from nexus_cloud.verificar_backup import pg_environment


class GeneratorTests(unittest.TestCase):
    def test_reproduction(self):
        one = generate(42, date(2026, 10, 25), 'test')
        two = generate(42, date(2026, 10, 25), 'test')
        three = generate(43, date(2026, 10, 25), 'test')
        self.assertEqual(one, two)
        self.assertNotEqual(digest(one), digest(three))

    def test_dates_and_coverage(self):
        for seed, day in [(0, date(2024, 2, 29)), (7, date(2025, 3, 31)), (42, date(2026, 10, 25))]:
            with self.subTest(seed=seed, day=day):
                data = generate(seed, day, 'test')
                self.assertEqual({t: len(r) for t, r in data.items()}, COUNTS)
                for table, records in data.items():
                    self.assertEqual(len({r[0] for r in records}), len(records), table)
                self.assertEqual({r[5] for r in data['contratos']}, {'ativo', 'suspenso', 'cancelado'})
                self.assertEqual({r[5] for r in data['pagamentos']}, {'pago', 'pendente', 'atrasado'})
                self.assertTrue(any(r[3] and r[3] > r[2] for r in data['pagamentos']))
                linked_clients = {r[1] for r in data['contratos']}
                linked_services = {r[2] for r in data['contratos']}
                self.assertLess(len(linked_clients), len(data['clientes']))
                self.assertLess(len(linked_services), len(data['servico']))
                self.assertLess(len(linked_clients), len(data['contratos']))
                self.assertEqual(len({(r[1], r[2]) for r in data['pagamentos']}), 30000)
                self.assertEqual(len({r[1] for r in data['clientes']}), 1000)


    def test_realistic_names_and_invalid_values(self):
        today=date(2026,10,25)
        data=generate(42,today,'test')
        for table in ('clientes','servico','servidores'):
            self.assertFalse(any(ARTIFICIAL_TEXT.search(r[1]) for r in data[table]))
        self.assertEqual(data['clientes'][0][1], 'Instituto de Ensino Acácia do Norte')
        for table,index,column,value in [('servico',0,4,Decimal('-0.01')),
                                         ('servidores',0,3,0),('clientes',0,1,' '),
                                         ('pagamentos',0,3,today+timedelta(days=1)),
                                         ('servico',0,3,Decimal('NaN'))]:
            with self.subTest(table=table,column=column):
                changed={t:list(r) for t,r in data.items()}
                row=list(changed[table][index]);row[column]=value;changed[table][index]=tuple(row)
                with self.assertRaises(LoadError): validate(changed,today)
        changed={t:list(r) for t,r in data.items()}
        row=list(changed['pagamentos'][0]);row[4]+=Decimal('0.01');changed['pagamentos'][0]=tuple(row)
        with self.assertRaises(LoadError): check_nominal_change(data,changed)

    def test_validation_with_python_optimized(self):
        code="""from datetime import date
from decimal import Decimal
from nexus_cloud.popular import generate,validate,LoadError
r=generate(42,date(2026,10,25),'optimized-test')
p=list(r['servico'][0]);p[4]=Decimal('-1');r['servico'][0]=tuple(p)
try: validate(r,date(2026,10,25))
except LoadError: raise SystemExit(0)
raise SystemExit(1)
"""
        result=subprocess.run([sys.executable,'-O','-c',code],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


class PostgreSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin=psycopg.connect(os.environ.get('DATABASE_URL',''),autocommit=True,connect_timeout=10)
        cls.database='nexus_test_'+uuid.uuid4().hex[:16]
        cls.created=False
        try:
            cls.admin.execute(sql.SQL('CREATE DATABASE {} TEMPLATE template0').format(sql.Identifier(cls.database)))
            cls.created=True
            cls.params=psycopg.conninfo.conninfo_to_dict(cls.admin.info.dsn)
            cls.params['dbname']=cls.database
            with psycopg.connect(**cls.params) as conn:
                conn.execute('CREATE SCHEMA serv')
                conn.execute(Path('nexus_cloud/tabelas.sql').read_text())
        except BaseException:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        if cls.created:
            cls.admin.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(cls.database)))
        cls.admin.close()

    def test_audit_detects_cross_table_date_error(self):
        with psycopg.connect(**self.params) as conn:
            conn.execute("SET LOCAL TIME ZONE 'America/Fortaleza'")
            before=signature(conn)
            today=conn.execute('SELECT CURRENT_DATE').fetchone()[0]
            load(conn,generate(42,today,'date-audit-test'))
            self.assertEqual(audit(conn,today)['violations'],{})
            conn.execute("""UPDATE serv.pagamentos p SET data_vencimento=c.data_inicio-500
                FROM serv.contratos c WHERE c.id=p.id_contrato
                AND p.id=(SELECT min(id) FROM serv.pagamentos)""")
            self.assertEqual(audit(conn,today)['checks']['pagamentos.vencimento_antes_inicio'],1)
            conn.rollback()
            self.assertEqual(digest(signature(conn)),digest(before))

    def test_copy_reexecution_collision_constraints_and_rollback(self):
        conn = psycopg.connect(**self.params)
        try:
            conn.execute("SET LOCAL lock_timeout = '15s'")
            conn.execute('SELECT pg_advisory_xact_lock(736782501)')
            for table in sorted(COLUMNS):
                conn.execute(sql.SQL('LOCK TABLE serv.{} IN SHARE ROW EXCLUSIVE MODE').format(sql.Identifier(table)))
            original_schema = digest(inspect(conn))
            before = {t: conn.execute(sql.SQL('SELECT count(*) FROM serv.{}').format(sql.Identifier(t))).fetchone()[0]
                      for t in COLUMNS}
            sequences = conn.execute("SELECT sequencename, last_value FROM pg_sequences WHERE schemaname='serv' ORDER BY sequencename").fetchall()
            today = conn.execute('SELECT CURRENT_DATE').fetchone()[0]
            data = generate(42, today, 'nexus-test-rollback-v1')
            self.assertEqual(load(conn, data), COUNTS)
            self.assertEqual(load(conn, data), {t: 0 for t in COUNTS})
            changed = {t: list(r) for t, r in data.items()}
            row = list(changed['clientes'][0])
            row[1] = 'Colisão de teste'
            changed['clientes'][0] = tuple(row)
            with self.assertRaises(LoadError):
                load(conn, changed)
            invalid = list(data['pagamentos'][0])
            invalid[0] += 40000
            invalid[4] = -1
            with self.assertRaises(psycopg.IntegrityError):
                with conn.transaction():
                    command = sql.SQL('COPY serv.pagamentos ({}) FROM STDIN').format(
                        sql.SQL(', ').join(map(sql.Identifier, COLUMNS['pagamentos'])))
                    with conn.cursor().copy(command) as batch:
                        batch.write_row(invalid)
            self.assertEqual(digest(inspect(conn)), original_schema)
            self.assertEqual(conn.execute("SELECT sequencename, last_value FROM pg_sequences WHERE schemaname='serv' ORDER BY sequencename").fetchall(), sequences)
            conn.rollback()
            after = {t: conn.execute(sql.SQL('SELECT count(*) FROM serv.{}').format(sql.Identifier(t))).fetchone()[0]
                     for t in COLUMNS}
            self.assertEqual(before, after)
            self.assertEqual(digest(inspect(conn)), original_schema)
        finally:
            conn.rollback()
            conn.close()


    def test_empty_database_cli_dry_run_and_reexecution(self):
        env=pg_environment(self.admin,self.database)
        env.pop('DATABASE_URL',None)
        with tempfile.TemporaryDirectory(prefix='nexus-cli-') as directory:
            command=[sys.executable,'nexus_cloud/popular.py','--seed','42','--state-dir',directory]
            dry=subprocess.run(command+['--dry-run'],env=env,capture_output=True,text=True)
            self.assertEqual(dry.returncode,0,dry.stderr)
            self.assertEqual(list(Path(directory).glob('*.json')),[])
            with psycopg.connect(**self.params) as conn:
                self.assertEqual(signature(conn)['counts'],{t:0 for t in COUNTS})
            fresh=subprocess.run(command,env=env,capture_output=True,text=True)
            self.assertEqual(fresh.returncode,0,fresh.stderr)
            for table,count in COUNTS.items():
                self.assertIn(f'{table}: {count:,}'.replace(',','.'),fresh.stdout)
            again=subprocess.run(command,env=env,capture_output=True,text=True)
            self.assertEqual(again.returncode,0,again.stderr)
            for table in COUNTS: self.assertIn(f'{table}: 0',again.stdout)
            with psycopg.connect(**self.params) as conn:
                baseline=signature(conn)
                self.assertEqual(audit(conn)['violations'],{})
            # Trocar dataset não pode duplicar as entidades com novos IDs.
            duplicate=subprocess.run(command+['--dataset','duplicate-catalog'],env=env,capture_output=True,text=True)
            self.assertEqual(duplicate.returncode,1)
            with psycopg.connect(**self.params) as conn:
                self.assertEqual(digest(signature(conn)),digest(baseline))


if __name__ == '__main__':
    unittest.main()
