WITH contracts AS (
    SELECT c.*, p.mandate FROM finance.contracts c JOIN finance.portfolios p USING (portfolio_id)
), payments AS (
    SELECT i.*, c.portfolio_id, c.kind, c.term_months, c.mandate, c.originated_on, c.matures_on
    FROM finance.installments i JOIN contracts c USING (contract_id)
), months AS (
    SELECT valid_from, valid_until, regime, monthly_inflation FROM finance.economic_months
), monthly_cash AS (
    SELECT date_trunc('month', paid_on::timestamp)::date AS month, portfolio_id,
           sum(nominal_amortization + nominal_interest) AS receipts
    FROM payments GROUP BY 1, 2
), cash AS (
    SELECT paid_on AS day, portfolio_id, nominal_amortization + nominal_interest AS amount FROM payments
    UNION ALL
    SELECT originated_on, portfolio_id, -original_principal FROM contracts
), daily_cash AS (
    SELECT day, portfolio_id, sum(amount) AS amount FROM cash GROUP BY day, portfolio_id
), cash_path AS (
    SELECT sum(amount) OVER (PARTITION BY portfolio_id ORDER BY day) AS balance FROM daily_cash
), checks(id, ok) AS (VALUES
    ('F01', (SELECT count(DISTINCT (mandate, kind)) = 6 AND count(DISTINCT term_months) = 3 FROM contracts)),
    ('F02', (SELECT count(DISTINCT date_trunc('month', day::timestamp)) = 12
             AND min(amount) < 0 AND max(amount) > 0 FROM cash WHERE day < DATE '2025-01-01')),
    ('F03', (SELECT count(DISTINCT (paid_on, kind)) = 4
             FROM payments WHERE (accrued_from, paid_on) IN (
                 (DATE '2024-01-31', DATE '2024-02-29'), (DATE '2025-01-31', DATE '2025-02-28')))),
    ('F04', (SELECT count(DISTINCT regime) = 3 AND count(*) FILTER (WHERE monthly_inflation < 0) = 1 FROM months)),
    ('F05', (SELECT count(*) FILTER (WHERE matures_on >= DATE '2025-02-01') > 0
                AND count(*) FILTER (WHERE matures_on BETWEEN DATE '2025-01-01' AND DATE '2025-01-31') > 0
             FROM contracts WHERE originated_on < DATE '2025-01-01')),
    ('F06', (SELECT count(DISTINCT (kind, extract(day FROM originated_on) = 15, extract(day FROM matures_on) = 15)) = 8
             FROM contracts)),
    ('F07', (SELECT count(DISTINCT portfolio_id) >= 2 FROM payments p
             WHERE p.kind = 'inflation_linked' AND p.paid_on >= DATE '2026-01-01' AND p.paid_on < DATE '2026-02-01'
               AND EXISTS (SELECT FROM finance.installments i WHERE i.contract_id = p.contract_id
                           AND i.paid_on >= DATE '2026-02-01' AND i.paid_on < DATE '2026-03-01'))),
    ('F08', (SELECT count(DISTINCT (c.mandate, c.kind, m.regime)) = 18
             FROM contracts c JOIN months m ON c.originated_on >= m.valid_from AND c.originated_on < m.valid_until)),
    ('F09', (SELECT count(*) = (SELECT count(*) FROM finance.portfolios) AND min(active_months) > 1
               AND min(distinct_receipts) > 1 FROM (
                 SELECT count(*) AS active_months, count(DISTINCT receipts) AS distinct_receipts
                 FROM monthly_cash WHERE month BETWEEN DATE '2025-01-01' AND DATE '2025-12-01' GROUP BY portfolio_id
               ) by_portfolio)),
    ('F10', (SELECT count(DISTINCT kind) = 2 AND count(DISTINCT paid_on) > 1
             FROM payments WHERE originated_on <= DATE '2024-07-01' AND paid_on > DATE '2024-07-01')),
    ('F11', (SELECT count(DISTINCT (extract(year FROM day), p.mandate, amount > 0)) = 12
             FROM cash c JOIN finance.portfolios p USING (portfolio_id) WHERE day < DATE '2026-01-01')),
    ('F12', (SELECT min(balance) < 0 AND max(balance) > 0 FROM cash_path)),
    ('F13', (SELECT count(DISTINCT mandate) = 3 AND count(DISTINCT paid_on) > 1
             FROM payments WHERE originated_on <= DATE '2024-12-31' AND paid_on > DATE '2024-12-31')),
    ('F14', (SELECT count(DISTINCT (kind, term_months)) = 6 FROM contracts WHERE matures_on < DATE '2026-01-01')),
    ('F15', (SELECT count(DISTINCT (extract(year FROM paid_on), originated_on >= DATE '2025-01-01')) >= 3
             FROM payments WHERE kind = 'inflation_linked' AND paid_on >= DATE '2025-01-01')),
    ('F16', (SELECT count(DISTINCT (term_months, extract(day FROM originated_on) = 15 OR extract(day FROM matures_on) = 15)) = 6
             FROM contracts)),
    ('F17', (SELECT count(DISTINCT p.mandate) = 3 AND min(active_months) >= 12 FROM (
                 SELECT portfolio_id, count(*) AS active_months FROM monthly_cash WHERE month >= DATE '2025-01-01'
                 GROUP BY portfolio_id
              ) recent JOIN finance.portfolios p USING (portfolio_id))
             AND (SELECT min(portfolios) >= 2 FROM (SELECT count(*) AS portfolios FROM finance.portfolios GROUP BY mandate) by_mandate)),
    ('F18', (SELECT count(DISTINCT month) = 12 FROM monthly_cash
             WHERE month BETWEEN DATE '2025-07-01' AND DATE '2025-12-01'
                OR month BETWEEN DATE '2026-07-01' AND DATE '2026-12-01')),
    ('F19', (SELECT count(DISTINCT mandate) = 3 AND count(DISTINCT portfolio_id) >= 3
             FROM contracts WHERE originated_on < DATE '2025-01-01')),
    ('F20', (SELECT count(DISTINCT (term_months, kind)) = 6 AND min(paid_on - accrued_from) < 28
             AND max(paid_on - accrued_from) >= 31 FROM payments)),
    ('F21', (SELECT count(DISTINCT mandate) = 3 AND count(DISTINCT paid_on) > 1
             FROM payments WHERE originated_on <= DATE '2025-01-01' AND paid_on > DATE '2025-01-01')),
    ('F22', (SELECT count(DISTINCT m.regime) = 3 AND count(DISTINCT c.kind) = 2
             FROM contracts c JOIN months m ON c.originated_on >= m.valid_from AND c.originated_on < m.valid_until)),
    ('F23', EXISTS (SELECT FROM payments WHERE paid_on BETWEEN DATE '2024-12-01' AND DATE '2024-12-31'
                    GROUP BY portfolio_id HAVING count(DISTINCT kind) = 2 AND min(paid_on - accrued_from) < 28))
)
SELECT id FROM checks WHERE ok IS DISTINCT FROM true ORDER BY id;
