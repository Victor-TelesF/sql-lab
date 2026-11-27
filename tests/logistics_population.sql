-- Maintenance probes. Report only challenges missing their prerequisites.
WITH journey AS (
    SELECT s.*, n.network, s.ready_at::date AS day, h.role AS transfer,
           a.departs_at AS departed, a.arrives_at AS transferred, b.departs_at AS onward,
           b.arrives_at AS delivered, e1.trip_id AS first_trip, e2.trip_id AS second_trip
    FROM logistics.shipments s JOIN logistics.nodes n ON n.node_id=s.origin_id
    JOIN logistics.events e1 ON e1.shipment_id=s.shipment_id AND e1.stage=1 AND e1.kind='load'
    JOIN logistics.events e2 ON e2.shipment_id=s.shipment_id AND e2.stage=2 AND e2.kind='unload'
    JOIN logistics.trips a ON a.trip_id=e1.trip_id JOIN logistics.trips b ON b.trip_id=e2.trip_id
    JOIN logistics.legs l ON l.leg_id=a.leg_id JOIN logistics.nodes h ON h.node_id=l.destination_id
), daily AS (
    SELECT network, day, count(*) AS loads, sum(pallets) AS demand, count(DISTINCT transfer) AS corridors,
           count(*) FILTER (WHERE due_at::time='12:00') AS urgent,
           count(*) FILTER (WHERE delivered>due_at) AS late,
           sum(pallets) FILTER (WHERE transfer='hub' AND transferred::time<='08:40') AS hub_demand,
           coalesce(sum(pallets) FILTER (WHERE transfer='hub' AND onward::time>'09:01'),0) AS queue,
           count(*) FILTER (WHERE transferred::time<='08:30') AS at_transfer,
           count(*) FILTER (WHERE departed::time<='08:30' AND transferred::time>'08:30') AS moving,
           min(onward-transferred) AS shortest, max(onward-transferred) AS longest
    FROM journey GROUP BY network,day
), peak AS (
    SELECT * FROM daily WHERE extract(isodow FROM day) IN (4,5)
), inversions AS (
    SELECT DISTINCT a.network,a.day FROM journey a JOIN journey b USING (network,day)
    WHERE a.transfer='hub' AND b.transfer='hub' AND a.due_at<b.due_at AND a.onward>b.onward
), distances AS (
    SELECT n.network, h.role, a.km+b.km AS km FROM logistics.legs a
    JOIN logistics.legs b ON b.origin_id=a.destination_id
    JOIN logistics.nodes n ON n.node_id=a.origin_id JOIN logistics.nodes h ON h.node_id=b.origin_id
), checks(id,ok) AS (
    VALUES
    ('L01',(SELECT count(*)=2*(SELECT count(*) FROM logistics.nodes WHERE role='origin') FROM distances)),
    ('L02',(SELECT bool_and(urgent>0 AND urgent<loads AND demand>0) FROM daily)),
    ('L03',EXISTS (SELECT FROM logistics.trips t WHERE departs_at::date='2024-01-01'
                   AND NOT EXISTS (SELECT FROM logistics.events e WHERE e.trip_id=t.trip_id))),
    ('L04',(SELECT bool_and(late>0 AND late<loads) FROM peak)),
    ('L05',(SELECT bool_and(queue>0 AND corridors=2) FROM peak)),
    ('L06',(SELECT bool_and(at_transfer>0 AND moving>0 AND at_transfer+moving=loads) FROM daily)),
    ('L07',(SELECT bool_and(ready_at<departed AND transferred>departed AND onward>transferred
                            AND delivered>onward) FROM journey WHERE day='2024-01-04')),
    ('L08',(SELECT bool_and(corridors=2) FROM daily)),
    ('L09',(SELECT bool_and(CASE WHEN extract(isodow FROM day) IN (4,5) THEN queue>0 ELSE queue=0 END)
            AND count(DISTINCT day)=28 FROM daily)),
    ('L10',(SELECT bool_and(shortest<interval '80 min' AND longest>=interval '80 min') FROM daily)),
    ('L11',(SELECT count(*) FROM inversions)=(SELECT count(*) FROM peak)),
    ('L12',(SELECT late=2 AND loads=9 FROM daily WHERE network=1 AND day='2024-01-04')),
    ('L13',(SELECT count(DISTINCT km)=2 FROM distances WHERE network=1)
           AND (SELECT demand>24 FROM daily WHERE network=1 AND day='2024-01-05')),
    ('L14',(SELECT count(DISTINCT day) FILTER (WHERE day<'2024-01-22')=21
            AND min(hub_demand)<12 AND max(hub_demand)>12 FROM daily WHERE network=1)),
    ('L15',(SELECT count(*) FILTER (WHERE day>='2024-01-22')=7 AND min(queue)=0 AND max(queue)>0
            FROM daily WHERE network=1)),
    ('L16',(SELECT count(DISTINCT second_trip)=3 AND count(DISTINCT pallets)>=2 FROM journey
            WHERE network=1 AND day='2024-01-11')),
    ('L17',(SELECT count(*)=8 AND min(queue)>0 FROM peak WHERE network=1)),
    ('L18',(SELECT shortest>=interval '20 min' AND longest>shortest AND late>0
            FROM daily WHERE network=1 AND day='2024-01-12'))
)
SELECT id FROM checks WHERE ok IS DISTINCT FROM true ORDER BY id;
