CREATE TABLE telemetry.ingestion_batches (
    batch_id integer PRIMARY KEY,
    opened_at timestamptz NOT NULL,
    closed_at timestamptz NOT NULL,
    CHECK (opened_at < closed_at)
);

-- Existing receipts predate batch tracking and keep a null batch.
ALTER TABLE telemetry.readings_raw
    ADD COLUMN batch_id integer REFERENCES telemetry.ingestion_batches (batch_id);

CREATE TABLE telemetry.reprocessed_receipts (
    ingestion_id bigint PRIMARY KEY REFERENCES telemetry.readings_raw (ingestion_id),
    reprocessed_at timestamptz NOT NULL
);

CREATE FUNCTION telemetry.reprocess_batch(target_batch integer) RETURNS bigint
LANGUAGE plpgsql AS $$
DECLARE
    closure timestamptz;
    added bigint;
BEGIN
    -- Serialize concurrent replays of the same batch and coordinate with reloads.
    SELECT closed_at INTO closure
    FROM telemetry.ingestion_batches WHERE batch_id = target_batch FOR NO KEY UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Lote de ingestão desconhecido: %', target_batch;
    END IF;
    IF closure > statement_timestamp() THEN
        RAISE EXCEPTION 'Lote de ingestão ainda aberto: %', target_batch;
    END IF;

    INSERT INTO telemetry.reprocessed_receipts (ingestion_id, reprocessed_at)
    SELECT ingestion_id, statement_timestamp()
    FROM telemetry.readings_raw
    WHERE batch_id = target_batch
    ON CONFLICT (ingestion_id) DO NOTHING;

    GET DIAGNOSTICS added = ROW_COUNT;
    RETURN added;
END $$;
