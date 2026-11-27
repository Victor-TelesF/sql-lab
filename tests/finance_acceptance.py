"""Opt-in acceptance for finance using disposable Compose databases."""
from decimal import Decimal
from time import monotonic
from unittest.mock import patch

from integration import ROOT, database, facts, lab, metadata, query, run


def check_control_portfolio():
    # Independently calculated controls with the published 2026 price series.
    # The selected terms include 15, 29 and 31 actual days and a regime boundary.
    payments = query("""SELECT contract_id, period_no, paid_on - accrued_from,
                                base_amortization, nominal_amortization, nominal_interest, closing_base_balance
                         FROM finance.installments
                         WHERE (contract_id=1 AND period_no IN (1,2,7)) OR (contract_id=3 AND period_no IN (1,12))
                         ORDER BY contract_id, period_no;""")
    assert payments.splitlines() == [
        "1|1|15|100.00|100.00|1.13|600.03",
        "1|2|31|100.00|100.67|2.02|500.03",
        "1|7|15|100.03|104.26|0.17|0.00",
        "3|1|29|100.00|100.00|9.12|1100.00",
        "3|12|31|100.00|100.00|0.81|0.00",
    ], payments
    amortized = query("""SELECT sum(base_amortization) FILTER (WHERE paid_on <= DATE '2024-12-31'),
                                 sum(base_amortization) FILTER (WHERE paid_on = DATE '2025-01-31'),
                                 sum(base_amortization), sum(closing_base_balance) FILTER (WHERE paid_on = matures_on)
                          FROM finance.installments JOIN finance.contracts USING (contract_id)
                          WHERE contract_id IN (1,3);""")
    assert amortized == "1800.03|100.00|1900.03|0.00", amortized

    # Two dated receipts on 31 July. Valuation dates straddle the change in both
    # the market rate and the index. Compare at full precision before rounding.
    values = query("""WITH valuation(day) AS (VALUES (DATE '2024-06-30'), (DATE '2024-07-01')),
                           receipts AS (
                               SELECT sum(nominal_amortization + nominal_interest) AS cash, paid_on
                               FROM finance.installments
                               WHERE contract_id IN (1,3) AND paid_on = DATE '2024-07-31' GROUP BY paid_on
                           ), factors AS (
                               SELECT v.day, r.cash,
                                      power(1 + at_value.annual_discount_rate, (r.paid_on - v.day)::numeric / 365) AS discount,
                                      at_payment.price_index / at_value.price_index AS inflation
                               FROM valuation v CROSS JOIN receipts r
                               JOIN finance.economic_months at_value ON v.day >= at_value.valid_from AND v.day < at_value.valid_until
                               JOIN finance.economic_months at_payment ON r.paid_on >= at_payment.valid_from AND r.paid_on < at_payment.valid_until
                           )
                           SELECT day, cash / discount, (cash / inflation) / (discount / inflation)
                           FROM factors ORDER BY day;""")
    targets = {"2024-06-30": Decimal("207.022383194"), "2024-07-01": Decimal("206.147903590")}
    rows = [row.split("|") for row in values.splitlines()]
    assert {row[0] for row in rows} == targets.keys() and len(rows) == len(targets), values
    for day, nominal, real in rows:
        assert abs(Decimal(nominal) - targets[day]) <= Decimal("0.000001"), values
        assert abs(Decimal(nominal) - Decimal(real)) <= Decimal("0.01"), values


def check_mutations():
    mutations = (
        ("UPDATE finance.installments SET nominal_interest = nominal_interest + 0.01 WHERE contract_id=3 AND period_no=1",
         "UPDATE finance.installments SET nominal_interest = nominal_interest - 0.01 WHERE contract_id=3 AND period_no=1",
         "capitalização das parcelas"),
        ("UPDATE finance.installments SET closing_base_balance = closing_base_balance + 0.01 WHERE contract_id=1 AND period_no=1",
         "UPDATE finance.installments SET closing_base_balance = closing_base_balance - 0.01 WHERE contract_id=1 AND period_no=1",
         "conciliação ou capitalização"),
        ("UPDATE finance.installments SET accrued_from = accrued_from + 1 WHERE contract_id=1 AND period_no=1",
         "UPDATE finance.installments SET accrued_from = accrued_from - 1 WHERE contract_id=1 AND period_no=1",
         "Calendário, conciliação"),
        ("UPDATE finance.economic_months SET price_index = price_index + 0.00000001 WHERE valid_from = DATE '2024-07-01'",
         "UPDATE finance.economic_months SET price_index = price_index - 0.00000001 WHERE valid_from = DATE '2024-07-01'",
         "encadeamento do índice"),
    )
    for mutate, restore, message in mutations:
        query(mutate)
        result = run("validate", "--domain", "finance", succeeds=False)
        assert message in result.stderr, result.stderr
        query(restore)
    run("validate", "--domain", "finance")
    query("DELETE FROM finance.installments WHERE contract_id=1 AND period_no=7;")
    assert "quantidade de parcelas" in run("validate", "--domain", "finance", succeeds=False).stderr


def measure(profile, seed):
    start = monotonic()
    run("seed", "--domain", "finance", "--scale", profile, "--seed", str(seed), "--replace")
    loaded = monotonic()
    run("validate", "--domain", "finance")
    print(f"{profile} seed={seed} load={loaded - start:.2f}s validate={monotonic() - loaded:.2f}s", flush=True)
    for table in lab.DOMAINS["finance"].TABLES:
        relation = f"finance.{table}"
        stats = query(f"SELECT count(*), pg_table_size('{relation}'), pg_indexes_size('{relation}') FROM {relation};")
        print(f"{table}|{stats}", flush=True)


def main():
    population = (ROOT / "tests/finance_population.sql").read_text(encoding="utf-8")
    with database():
        run("up", "--domain", "finance")
        assert query("SELECT to_regnamespace('commerce') IS NULL AND to_regnamespace('telemetry') IS NULL;") == "t"
        print(query("SHOW server_version;"), flush=True)
        baseline = facts("finance")
        baseline_meta = metadata("finance")
        with patch.object(lab, "write_domain", side_effect=AssertionError("Repeated seed generated facts")):
            lab.seed_data(["finance"], "small", 2026)
        assert facts("finance") == baseline and metadata("finance") == baseline_meta
        run("up", "--domain", "commerce")
        assert facts("finance") == baseline and metadata("finance") == baseline_meta
        commerce, commerce_meta = facts("commerce"), metadata("commerce")
        for profile, seed in (("small", 2026), ("small", 2027), ("medium", 2026), ("large", 2026)):
            measure(profile, seed)
            missing = query(population)
            assert not missing, missing
            if profile == "small" and seed == 2026:
                assert facts("finance") == baseline
                check_control_portfolio()
                check_mutations()
            if seed == 2027:
                changed = facts("finance")
                assert changed["portfolios"] == baseline["portfolios"]
                for table in ("economic_months", "contracts", "installments"):
                    assert changed[table] != baseline[table]
        run("seed", "--domain", "finance", "--replace")
        assert facts("finance") == baseline
        assert facts("commerce") == commerce and metadata("commerce") == commerce_meta
        run("up")
        assert facts("finance") == baseline and facts("commerce") == commerce
        print("PASS: isolated and joint loads, reproduction, controls, mutations and challenge populations", flush=True)


if __name__ == "__main__":
    main()
