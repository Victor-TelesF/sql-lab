"""Lot 2 acceptance on a disposable PostgreSQL. Run from the repository root."""
from time import monotonic

from integration import ROOT, database, query, run

# Independently calculated from two sale lines (502.32 and 295.63) and two
# credits of 159.59. Check cent precision, sign and posting month separately.
YEAR_END_CONTROL = """
WITH sale AS (
    SELECT sum(quantity*unit_price-discount_amount) AS amount FROM commerce.order_items WHERE order_id=22
), postings AS (
    SELECT o.ordered_at AS posted, s.amount-(SELECT sum(amount) FROM commerce.refunds WHERE order_id=22) AS accrual,
           0 AS cash FROM commerce.orders o CROSS JOIN sale s WHERE o.order_id=22
    UNION ALL SELECT attempted_at,0,amount FROM commerce.payments WHERE order_id=22 AND status='captured'
    UNION ALL SELECT refunded_at,0,-amount FROM commerce.refunds WHERE order_id=22
)
SELECT to_char(posted,'YYYY-MM'),round(sum(accrual),2),round(sum(cash),2)
FROM postings GROUP BY 1 ORDER BY 1;
"""


def measure(profile, seed):
    start = monotonic()
    run("seed", "--domain", "commerce", "--scale", profile, "--seed", str(seed), "--replace")
    loaded = monotonic()
    run("validate", "--domain", "commerce")
    validated = monotonic()
    tables = query("""SELECT relname,pg_table_size(oid),pg_indexes_size(oid) FROM pg_class
        WHERE relnamespace='commerce'::regnamespace AND relkind='r' ORDER BY relname;""")
    print(f"{profile} seed={seed}: load {loaded-start:.2f}s, validate {validated-loaded:.2f}s", flush=True)
    for row in tables.splitlines():
        name, data_bytes, index_bytes = row.split("|")
        print(name, query(f"SELECT count(*) FROM commerce.{name}"), data_bytes, index_bytes, flush=True)


def main():
    requirements = (ROOT / "tests/commerce_population.sql").read_text(encoding="utf-8")
    with database():
        run("up", "--domain", "commerce")
        print(query("SHOW server_version;"), flush=True)
        for seed in (2026, 2027):
            measure("small", seed)
            missing = query(requirements)
            assert not missing, missing
            if seed == 2026:
                assert query(YEAR_END_CONTROL).splitlines() == ["2024-12|478.77|797.95", "2025-01|0.00|-319.18"]
                query("UPDATE commerce.orders SET customer_id=1;")
                assert "Perfis de frequência" in run("validate", "--domain", "commerce", succeeds=False).stderr
            else:
                query("""UPDATE commerce.refunds SET refunded_at='2024-12-31 23:59:59+00'
                         WHERE refunded_at>='2025-01-01';""")
                assert "janela de caixa" in run("validate", "--domain", "commerce", succeeds=False).stderr
        measure("medium", 2026)
        measure("large", 2026)
        histories = query("""WITH histories AS (
            SELECT c.customer_id,count(o.order_id) AS n FROM commerce.customers c
            LEFT JOIN commerce.orders o ON c.customer_id=o.customer_id AND o.status='completed' GROUP BY c.customer_id)
            SELECT min(n),max(n),count(DISTINCT n) FILTER (WHERE n BETWEEN 1 AND 49) FROM histories;""")
        low, high, intermediate = map(int, histories.split("|"))
        assert low == 0 and high > 50 and intermediate >= 2
        print("C14 large (min, max, distinct lengths 1..49):", histories, flush=True)


if __name__ == "__main__":
    main()
