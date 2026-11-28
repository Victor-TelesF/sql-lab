"""Exercise logistics only in a disposable Compose project."""
from datetime import date
import json
from time import monotonic
from unittest.mock import patch

from integration import ROOT, database, facts, lab, metadata, query, run


def evaluate(day, plan, deadlines=True):
    result = query(f"""SELECT issue FROM logistics.plan_violations(1, DATE '{day}',
        {lab.quote(json.dumps(plan))}::jsonb, {lab.quote(deadlines)}::boolean) ORDER BY issue;""")
    return result.splitlines()


def check_dispatch(day):
    rows = query(f"""SELECT s.shipment_id, a.trip_id, b.trip_id FROM logistics.shipments s
        JOIN logistics.shipment_stages a ON a.shipment_id=s.shipment_id AND a.stage=1
        JOIN logistics.shipment_stages b ON b.shipment_id=s.shipment_id AND b.stage=2
        WHERE origin_id=1 AND ready_at::date=DATE '{day}' ORDER BY ready_at;""")
    plan = [dict(zip(('shipment_id', 'first_trip', 'second_trip'), map(int, row.split('|'))))
            for row in rows.splitlines()]
    assert len(plan) == 9 and not evaluate(day, plan, False)
    assert evaluate(day, plan) == ['deadline', 'deadline']
    early, late = plan[0]['second_trip'], plan[4]['second_trip']
    for i in (2, 3):
        plan[i]['second_trip'], plan[i+4]['second_trip'] = late, early
    assert not evaluate(day, plan)
    # No more than 24 pallets can take the shorter route. A plan reaching
    # that bound is a cost control independent of the dispatch generator.
    cost_data = query(f"""SELECT a.trip_id, b.trip_id, a.capacity, l1.km+l2.km
        FROM logistics.trips a JOIN logistics.legs l1 USING (leg_id)
        JOIN logistics.legs l2 ON l2.origin_id=l1.destination_id
        JOIN logistics.trips b ON b.leg_id=l2.leg_id
        WHERE l1.origin_id=1 AND a.departs_at::date=DATE '{day}'
          AND b.departs_at::date=a.departs_at::date;""")
    km = {}
    for row in cost_data.splitlines():
        first, second, capacity, distance = map(int, row.split('|'))
        km[first, second] = distance
        if first == plan[0]['first_trip']:
            assert capacity == 24 and distance == 90
    sizes = [int(x) for x in query(f"""SELECT pallets FROM logistics.shipments WHERE origin_id=1
                                      AND ready_at::date=DATE '{day}' ORDER BY ready_at;""").splitlines()]

    def work():
        return sum(size * km[item['first_trip'], item['second_trip']] for size, item in zip(sizes, plan))

    lower_bound = 24*90 + (sum(sizes)-24)*125
    assert work() == lower_bound
    # Use spare relay space to advance one shipment from the afternoon hub trip.
    assert plan[4]['second_trip'] == late
    plan[4].update(first_trip=plan[-1]['first_trip'], second_trip=plan[-1]['second_trip'])
    assert not evaluate(day, plan) and work() == lower_bound + sizes[4]*35
    assert evaluate(day, plan[:-1]) == ['missing']
    assert 'duplicate' in evaluate(day, plan + [plan[-1]])
    assert 'unexpected' in evaluate(day, plan + [dict(plan[0], shipment_id=-1)])
    assert 'route' in evaluate(day, [dict(plan[0], second_trip=plan[-1]['second_trip']), *plan[1:]])
    overloaded = [dict(item, first_trip=plan[-1]['first_trip'], second_trip=plan[-1]['second_trip'])
                  for item in plan]
    assert 'capacity' in evaluate(day, overloaded, False)
    yesterday = query(f"""SELECT min(trip_id) FROM logistics.trips WHERE leg_id=1
                          AND departs_at::date=DATE '{day}'-1;""")
    assert 'time' in evaluate(day, [dict(plan[0], first_trip=int(yesterday)), *plan[1:]])


def check_time_boundaries():
    # The Monday morning trip carries three loads, one of them due at noon.
    results = query("""
        BEGIN;
        CREATE TEMP VIEW monday_plan AS
            SELECT jsonb_agg(jsonb_build_object('shipment_id',s.shipment_id,
                             'first_trip',a.trip_id,'second_trip',b.trip_id)) AS proposal
            FROM logistics.shipments s JOIN logistics.shipment_stages a USING (shipment_id)
            JOIN logistics.shipment_stages b USING (shipment_id)
            WHERE s.origin_id=1 AND s.ready_at::date='2024-01-01'
              AND a.stage=1 AND b.stage=2;
        CREATE TEMP VIEW violations AS
            SELECT issue FROM monday_plan,
                logistics.plan_violations(1,DATE '2024-01-01',proposal,true);
        UPDATE logistics.trips SET arrives_at='2024-01-01 08:40+00' WHERE trip_id=1;
        UPDATE logistics.trips SET arrives_at='2024-01-01 12:00+00' WHERE trip_id=2;
        SELECT count(*) FROM violations;
        UPDATE logistics.trips SET arrives_at=arrives_at+interval '1 minute' WHERE trip_id IN (1,2);
        SELECT issue, count(*) FROM violations GROUP BY issue ORDER BY issue;
        ROLLBACK;
    """)
    assert results.splitlines() == ['0', 'deadline|1', 'time|3'], results


def check_mutations():
    def reject(change, restore, message):
        query(change)
        assert message in run('validate', '--domain', 'logistics', succeeds=False).stderr
        query(restore)

    reject("DELETE FROM logistics.shipment_stages WHERE shipment_id=1 AND stage=1",
           "INSERT INTO logistics.shipment_stages VALUES (1,1,1)", 'Cobertura das etapas')
    original_release = query("SELECT ready_at FROM logistics.shipments WHERE shipment_id=1")
    reject("UPDATE logistics.shipments SET ready_at='2024-01-01 07:01+00' WHERE shipment_id=1",
           f"UPDATE logistics.shipments SET ready_at={lab.quote(original_release)} WHERE shipment_id=1",
           'Cronologia')
    reject("UPDATE logistics.shipments SET destination_id=2 WHERE shipment_id=1",
           "UPDATE logistics.shipments SET destination_id=4 WHERE shipment_id=1", 'Continuidade')
    reject("UPDATE logistics.trips SET capacity=11 WHERE trip_id=32",
           "UPDATE logistics.trips SET capacity=12 WHERE trip_id=32", 'Capacidade por partida')
    reject("UPDATE logistics.shipments SET due_at=due_at+interval '4 hours' WHERE shipment_id=37",
           "UPDATE logistics.shipments SET due_at=due_at-interval '4 hours' WHERE shipment_id=37",
           'Picos de demanda')
    run('validate', '--domain', 'logistics')


def measure(profile, seed, population):
    start = monotonic()
    run('seed', '--domain', 'logistics', '--scale', profile, '--seed', str(seed), '--replace')
    loaded = monotonic()
    run('validate', '--domain', 'logistics')
    validated = monotonic()
    missing = query(population)
    assert not missing, missing
    for day in (4, 5, 11, 12):
        check_dispatch(date(2024, 1, day))
    print(f'{profile} seed={seed} load={loaded-start:.2f}s validate={validated-loaded:.2f}s', flush=True)
    for table in lab.DOMAINS['logistics'].TABLES:
        name = f'logistics.{table}'
        print(table, query(f"SELECT count(*), pg_table_size('{name}'), pg_indexes_size('{name}') FROM {name};"),
              flush=True)


def main():
    population = (ROOT / 'tests/logistics_population.sql').read_text()
    with database():
        run('up', '--domain', 'logistics')
        print(query('SHOW server_version'), flush=True)
        assert query('SELECT domain FROM lab.dataset') == 'logistics'
        assert query("SELECT count(*) FROM pg_namespace WHERE nspname IN "
                     "('commerce','telemetry','finance','weather','ocean')") == '0'
        original, manifest = facts('logistics'), metadata('logistics')
        with patch.object(lab, 'write_domain', side_effect=AssertionError('Repeated generation')):
            lab.seed_data(['logistics'], 'small', 2026)
        run('up', '--domain', 'commerce', '--seed', '2031')
        assert (facts('logistics'), metadata('logistics')) == (original, manifest)
        commerce = facts('commerce'), metadata('commerce')
        check_time_boundaries()
        check_mutations()
        measure('small', 2027, population)
        changed = facts('logistics')
        assert all(changed[t] != original[t] for t in ('shipments','trips'))
        assert all(changed[t] == original[t] for t in ('nodes','legs','shipment_stages'))
        measure('small', 2026, population)
        assert facts('logistics') == original
        for profile in ('medium', 'large'):
            measure(profile, 2026, population)
        assert commerce == (facts('commerce'), metadata('commerce'))
        print('PASS: logistics population, feasibility, mutations, reproduction and isolation', flush=True)


if __name__ == '__main__':
    main()
