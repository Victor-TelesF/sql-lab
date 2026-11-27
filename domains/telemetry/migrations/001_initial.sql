CREATE SCHEMA telemetry;
CREATE TABLE telemetry.sensors (
    sensor_code text PRIMARY KEY,
    site text NOT NULL,
    installed_at timestamptz NOT NULL,
    min_temperature numeric(6,2) NOT NULL,
    max_temperature numeric(6,2) NOT NULL,
    CHECK (min_temperature < max_temperature)
);
CREATE TABLE telemetry.readings_raw (
    ingestion_id bigint PRIMARY KEY,
    source_event_id text NOT NULL,
    sensor_code text NOT NULL,
    observed_at timestamptz NOT NULL,
    received_at timestamptz NOT NULL,
    temperature_c numeric(7,2),
    battery_pct integer
);
COMMENT ON TABLE telemetry.readings_raw IS 'Entrada bruta intencionalmente imperfeita. Não corrigir os dados de origem.';
