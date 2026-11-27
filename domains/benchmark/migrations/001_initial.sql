CREATE SCHEMA benchmark;

CREATE TABLE benchmark.accounts (
    account_id integer PRIMARY KEY CHECK (account_id BETWEEN 1 AND 204)
);

CREATE TABLE benchmark.events (
    event_id bigint PRIMARY KEY CHECK (event_id > 0),
    account_id integer NOT NULL REFERENCES benchmark.accounts(account_id),
    observed_at timestamptz NOT NULL,
    failed boolean NOT NULL,
    latency_ms integer NOT NULL,
    response_bytes integer NOT NULL,
    CHECK ((failed AND latency_ms BETWEEN 250 AND 429 AND response_bytes = 0)
        OR (NOT failed AND latency_ms BETWEEN 20 AND 199 AND response_bytes BETWEEN 128 AND 8191))
);
