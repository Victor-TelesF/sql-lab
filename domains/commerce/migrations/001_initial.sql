CREATE SCHEMA commerce;
CREATE TABLE commerce.customers (
    customer_id bigint PRIMARY KEY,
    registered_at timestamptz NOT NULL,
    region text NOT NULL CHECK (region IN ('N','NE','CO','SE','S')),
    acquisition_channel text NOT NULL
);
CREATE TABLE commerce.products (
    product_id integer PRIMARY KEY,
    name text NOT NULL,
    category text NOT NULL,
    list_price numeric(12,2) NOT NULL CHECK (list_price > 0),
    unit_cost numeric(12,2) NOT NULL CHECK (unit_cost > 0)
);
CREATE TABLE commerce.orders (
    order_id bigint PRIMARY KEY,
    customer_id bigint NOT NULL REFERENCES commerce.customers,
    ordered_at timestamptz NOT NULL,
    status text NOT NULL CHECK (status IN ('completed','cancelled','pending')),
    channel text NOT NULL CHECK (channel IN ('web','app','partner')),
    promised_at timestamptz NOT NULL,
    delivered_at timestamptz,
    CHECK (promised_at >= ordered_at),
    CHECK (delivered_at IS NULL OR delivered_at >= ordered_at)
);
CREATE TABLE commerce.order_items (
    order_id bigint NOT NULL REFERENCES commerce.orders,
    line_no smallint NOT NULL,
    product_id integer NOT NULL REFERENCES commerce.products,
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price numeric(12,2) NOT NULL CHECK (unit_price > 0),
    unit_cost numeric(12,2) NOT NULL CHECK (unit_cost > 0),
    discount_amount numeric(12,2) NOT NULL CHECK (discount_amount >= 0),
    PRIMARY KEY (order_id, line_no),
    CHECK (discount_amount <= quantity * unit_price)
);
CREATE TABLE commerce.payments (
    payment_id bigint PRIMARY KEY,
    order_id bigint NOT NULL REFERENCES commerce.orders,
    attempted_at timestamptz NOT NULL,
    status text NOT NULL CHECK (status IN ('captured','failed')),
    amount numeric(12,2) NOT NULL CHECK (amount > 0)
);
CREATE TABLE commerce.refunds (
    refund_id bigint PRIMARY KEY,
    order_id bigint NOT NULL REFERENCES commerce.orders,
    refunded_at timestamptz NOT NULL,
    amount numeric(12,2) NOT NULL CHECK (amount > 0),
    reason text NOT NULL
);
COMMENT ON SCHEMA commerce IS 'Comércio sintético. Valores BRL, instantes UTC. Dicionário em docs/data-dictionary.md.';
COMMENT ON COLUMN commerce.order_items.discount_amount IS 'Desconto da linha inteira, não por unidade.';
COMMENT ON COLUMN commerce.order_items.unit_cost IS 'Custo histórico por unidade na venda.';
