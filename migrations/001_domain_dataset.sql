-- Upgrade the singleton emitted by revision 01aa79ee4a04. These dimensions
-- and fingerprints describe that release, even after the generators evolve.
CREATE TABLE IF NOT EXISTS lab.dataset (
    domain text PRIMARY KEY,
    manifest jsonb NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT now()
);

DO $$
DECLARE
    legacy_manifest jsonb;
    profiles constant jsonb := '{
      "small":{"customers":300,"orders":1200,"sensors":12,"slots":800},
      "medium":{"customers":3000,"orders":30000,"sensors":48,"slots":2500},
      "large":{"customers":12000,"orders":300000,"sensors":120,"slots":10000}
    }';
BEGIN
    IF NOT EXISTS (SELECT FROM information_schema.columns
                   WHERE table_schema='lab' AND table_name='dataset' AND column_name='id') THEN
        RETURN;
    END IF;

    SELECT manifest INTO legacy_manifest FROM lab.dataset;
    IF FOUND AND (
        profiles->(legacy_manifest->>'scale') IS NULL
        OR jsonb_typeof(legacy_manifest->'seed') IS DISTINCT FROM 'number'
        OR legacy_manifest->>'seed' !~ '^-?[0-9]+$'
        OR legacy_manifest IS DISTINCT FROM jsonb_build_object(
            'version', 1, 'generator_sha256', '578b5fae015a3ad089b98f8c91f4a55c091252f8b5101eafe40b4ce5ed5f517b',
            'scale', legacy_manifest->'scale', 'seed', legacy_manifest->'seed', 'dimensions', profiles->(legacy_manifest->>'scale'))
    ) THEN
        RAISE EXCEPTION 'Manifesto legado desconhecido. Conversão cancelada.';
    END IF;

    CREATE TEMP TABLE legacy_dataset ON COMMIT DROP AS SELECT manifest, loaded_at FROM lab.dataset;
    DELETE FROM lab.dataset;
    ALTER TABLE lab.dataset DROP COLUMN id, ADD COLUMN domain text PRIMARY KEY;

    INSERT INTO lab.dataset(domain, manifest, loaded_at)
    SELECT d.name, jsonb_build_object(
        'version', 2, 'scale', m->'scale', 'seed', m->'seed',
        'generator_sha256', d.fingerprint, 'dimensions', d.dimensions
    ), loaded_at
    FROM (SELECT manifest AS m, loaded_at FROM legacy_dataset) old
    CROSS JOIN LATERAL (VALUES
        ('commerce', '3a7e7fc298323ae0a101dc774ca5f1270e3c2fbc685a1b7f0e5102213c9c12d6',
         jsonb_build_object('customers', m#>'{dimensions,customers}', 'orders', m#>'{dimensions,orders}')),
        ('telemetry', 'eba7700a93de011b590bcb833826af172c61ec89b5c76917e894435780d0b559',
         jsonb_build_object('sensors', m#>'{dimensions,sensors}', 'slots', m#>'{dimensions,slots}'))
    ) d(name, fingerprint, dimensions);
END $$;
