CREATE SCHEMA finance;

CREATE TABLE finance.portfolios (
    portfolio_id integer PRIMARY KEY CHECK (portfolio_id > 0),
    mandate text NOT NULL CHECK (mandate IN ('nominal', 'balanced', 'inflation')),
    currency text NOT NULL CHECK (currency = 'BRL')
);

CREATE TABLE finance.economic_months (
    valid_from date PRIMARY KEY CHECK (extract(day FROM valid_from) = 1),
    valid_until date NOT NULL CHECK (valid_until = (valid_from + interval '1 month')::date),
    regime text NOT NULL CHECK (regime IN ('stable', 'pressure', 'easing')),
    annual_discount_rate numeric(8,6) NOT NULL CHECK (annual_discount_rate BETWEEN 0 AND 1),
    monthly_inflation numeric(8,6) CHECK (monthly_inflation BETWEEN -0.10 AND 0.10),
    price_index numeric(16,8) NOT NULL CHECK (price_index > 0 AND price_index < 'NaN'::numeric)
);

CREATE TABLE finance.contracts (
    contract_id integer PRIMARY KEY CHECK (contract_id > 0),
    portfolio_id integer NOT NULL REFERENCES finance.portfolios,
    kind text NOT NULL CHECK (kind IN ('fixed', 'inflation_linked')),
    originated_on date NOT NULL,
    matures_on date NOT NULL CHECK (matures_on > originated_on),
    term_months smallint NOT NULL CHECK (term_months IN (6, 9, 12)),
    original_principal numeric(14,2) NOT NULL CHECK (original_principal > 0 AND original_principal < 'NaN'::numeric),
    annual_coupon_rate numeric(8,6) NOT NULL CHECK (annual_coupon_rate BETWEEN 0 AND 1)
);

CREATE TABLE finance.installments (
    contract_id integer NOT NULL REFERENCES finance.contracts,
    period_no smallint NOT NULL CHECK (period_no > 0),
    accrued_from date NOT NULL,
    paid_on date NOT NULL CHECK (paid_on > accrued_from),
    base_amortization numeric(14,2) NOT NULL CHECK (base_amortization > 0 AND base_amortization < 'NaN'::numeric),
    nominal_amortization numeric(14,2) NOT NULL CHECK (nominal_amortization > 0 AND nominal_amortization < 'NaN'::numeric),
    nominal_interest numeric(14,2) NOT NULL CHECK (nominal_interest >= 0 AND nominal_interest < 'NaN'::numeric),
    closing_base_balance numeric(14,2) NOT NULL CHECK (closing_base_balance >= 0 AND closing_base_balance < 'NaN'::numeric),
    PRIMARY KEY (contract_id, period_no)
);
