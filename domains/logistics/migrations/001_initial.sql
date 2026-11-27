CREATE SCHEMA logistics;

CREATE TABLE logistics.nodes (
    node_id integer PRIMARY KEY,
    network integer NOT NULL CHECK (network > 0),
    role text NOT NULL CHECK (role IN ('origin','hub','relay','destination')),
    UNIQUE (network, role)
);

CREATE TABLE logistics.legs (
    leg_id integer PRIMARY KEY,
    origin_id integer NOT NULL REFERENCES logistics.nodes,
    destination_id integer NOT NULL REFERENCES logistics.nodes,
    km integer NOT NULL CHECK (km > 0),
    UNIQUE (origin_id, destination_id),
    CHECK (origin_id <> destination_id)
);

CREATE TABLE logistics.trips (
    trip_id integer PRIMARY KEY,
    leg_id integer NOT NULL REFERENCES logistics.legs,
    departs_at timestamptz NOT NULL,
    arrives_at timestamptz NOT NULL,
    capacity integer NOT NULL CHECK (capacity > 0),
    UNIQUE (leg_id, departs_at),
    CHECK (arrives_at > departs_at)
);

CREATE TABLE logistics.shipments (
    shipment_id integer PRIMARY KEY,
    origin_id integer NOT NULL REFERENCES logistics.nodes,
    destination_id integer NOT NULL REFERENCES logistics.nodes,
    ready_at timestamptz NOT NULL,
    due_at timestamptz NOT NULL,
    pallets integer NOT NULL CHECK (pallets > 0),
    CHECK (ready_at < due_at AND origin_id <> destination_id)
);

CREATE TABLE logistics.events (
    shipment_id integer NOT NULL REFERENCES logistics.shipments,
    stage smallint NOT NULL CHECK (stage BETWEEN 1 AND 2),
    kind text NOT NULL CHECK (kind IN ('load','unload')),
    trip_id integer NOT NULL REFERENCES logistics.trips,
    occurred_at timestamptz NOT NULL,
    pallets integer NOT NULL CHECK (pallets > 0),
    PRIMARY KEY (shipment_id, stage, kind)
);

-- Evaluate a complete proposed dispatch for one origin and UTC operating day.
CREATE FUNCTION logistics.plan_violations(p_origin integer, p_day date, proposal jsonb,
                                          require_on_time boolean DEFAULT false)
RETURNS TABLE (issue text, object_id integer) LANGUAGE sql STABLE AS $$
    WITH demand AS (
        SELECT * FROM logistics.shipments
        WHERE origin_id=p_origin AND (ready_at AT TIME ZONE 'UTC')::date=p_day
    ), assignments AS (
        SELECT * FROM jsonb_to_recordset(proposal)
            AS a(shipment_id integer, first_trip integer, second_trip integer)
    ), routes AS (
        SELECT s.*, t1.trip_id AS first_id, t2.trip_id AS second_id,
               l1.origin_id AS start_node, l1.destination_id AS transfer_in,
               l2.origin_id AS transfer_out, l2.destination_id AS end_node,
               t1.departs_at AS start_at, t1.arrives_at AS transfer_at,
               t2.departs_at AS onward_at, t2.arrives_at AS end_at
        FROM assignments a JOIN demand s USING (shipment_id)
        LEFT JOIN logistics.trips t1 ON t1.trip_id=a.first_trip
        LEFT JOIN logistics.legs l1 ON l1.leg_id=t1.leg_id
        LEFT JOIN logistics.trips t2 ON t2.trip_id=a.second_trip
        LEFT JOIN logistics.legs l2 ON l2.leg_id=t2.leg_id
    ), usage AS (
        SELECT trip_id, sum(pallets) AS pallets
        FROM routes CROSS JOIN LATERAL (VALUES (first_id),(second_id)) AS v(trip_id)
        GROUP BY trip_id
    )
    SELECT 'empty_scope', p_origin WHERE NOT EXISTS (SELECT FROM demand)
    UNION ALL SELECT 'missing', shipment_id FROM demand d
        WHERE NOT EXISTS (SELECT FROM assignments a WHERE a.shipment_id=d.shipment_id)
    UNION ALL SELECT 'unexpected', shipment_id FROM assignments a
        WHERE NOT EXISTS (SELECT FROM demand d WHERE d.shipment_id=a.shipment_id)
    UNION ALL SELECT 'duplicate', shipment_id FROM assignments GROUP BY shipment_id HAVING count(*)>1
    UNION ALL SELECT 'route', shipment_id FROM routes
        WHERE first_id IS NULL OR second_id IS NULL OR start_node<>origin_id
           OR transfer_in<>transfer_out OR end_node<>destination_id
    UNION ALL SELECT 'time', shipment_id FROM routes
        WHERE start_at<ready_at OR onward_at<transfer_at+interval '20 minutes'
           OR (end_at AT TIME ZONE 'UTC')::date<>p_day
    UNION ALL SELECT 'deadline', shipment_id FROM routes WHERE require_on_time AND end_at>due_at
    UNION ALL SELECT 'capacity', trip_id FROM usage JOIN logistics.trips USING (trip_id)
        WHERE usage.pallets>capacity;
$$;
