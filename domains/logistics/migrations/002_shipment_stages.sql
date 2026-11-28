CREATE TABLE logistics.shipment_stages (
    shipment_id integer NOT NULL REFERENCES logistics.shipments,
    stage smallint NOT NULL CHECK (stage BETWEEN 1 AND 2),
    trip_id integer NOT NULL REFERENCES logistics.trips,
    PRIMARY KEY (shipment_id, stage)
);

-- Reserve the legacy name for the analytical timeline.
ALTER TABLE logistics.events RENAME TO legacy_events;

INSERT INTO logistics.shipment_stages (shipment_id, stage, trip_id)
SELECT shipment_id, stage, trip_id
FROM logistics.legacy_events
WHERE kind = 'load';

CREATE VIEW logistics.events AS
SELECT a.shipment_id, a.stage, e.kind, a.trip_id, e.occurred_at, s.pallets
FROM logistics.shipment_stages a
JOIN logistics.shipments s USING (shipment_id)
JOIN logistics.trips t USING (trip_id)
CROSS JOIN LATERAL (VALUES
    ('load'::text, t.departs_at),
    ('unload'::text, t.arrives_at)
) AS e(kind, occurred_at);

DO $$
BEGIN
    IF EXISTS (
        (SELECT * FROM logistics.legacy_events EXCEPT ALL SELECT * FROM logistics.events)
        UNION ALL
        (SELECT * FROM logistics.events EXCEPT ALL SELECT * FROM logistics.legacy_events)
    ) THEN
        RAISE EXCEPTION 'Eventos de logística incompatíveis com as alocações de carga por etapa.';
    END IF;
END;
$$;

DROP TABLE logistics.legacy_events;

-- This generator release changes the storage shape only. Keep the seed,
-- profile, dimensions and load time of previously installed official cargo.
UPDATE lab.dataset
SET manifest = manifest || jsonb_build_object(
    'version', 2,
    'generator_sha256', '31191d55598aa50ce9b81ef5281c83974689bcaf3738e36a9f68cfaaed0a140d'
)
WHERE domain = 'logistics'
  AND manifest -> 'version' = '1'::jsonb
  AND manifest ->> 'generator_sha256' = '567ea2cd17898812fe3b6e92e81b348c47224a5f748220247309f7db2e737ddc';
