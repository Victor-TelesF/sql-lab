-- Check the population of the exercises without publishing their results.
BEGIN;
SET LOCAL TIME ZONE 'UTC';
CREATE TEMP TABLE valid_sample ON COMMIT DROP AS
SELECT received.*, s.site, s.min_temperature, s.max_temperature,
       extract(epoch FROM received_at-observed_at)/60 AS delay
FROM (
    SELECT DISTINCT ON (source_event_id) *
    FROM telemetry.readings_raw
    WHERE observed_at < '2024-01-15'
    ORDER BY source_event_id, received_at, ingestion_id
) received JOIN telemetry.sensors s USING (sensor_code)
WHERE temperature_c BETWEEN -40 AND 85 AND battery_pct BETWEEN 0 AND 100;
CREATE INDEX ON valid_sample (sensor_code, observed_at);
ANALYZE valid_sample;

WITH daily AS (
    SELECT sensor_code, site, observed_at::date AS day, count(*) AS observations,
           count(*) FILTER (WHERE extract(hour FROM observed_at) BETWEEN 10 AND 15) AS six_hours,
           count(*) FILTER (WHERE temperature_c NOT BETWEEN min_temperature AND max_temperature) AS exposed
    FROM valid_sample GROUP BY 1,2,3
), site_daily AS (
    SELECT site, day, sum(observations) AS observations, sum(exposed) AS exposed
    FROM daily GROUP BY site, day
), thermal_cycle AS (
    SELECT site, avg(temperature_c) FILTER (WHERE extract(hour FROM observed_at) IN (15,16)) -
        avg(temperature_c) FILTER (WHERE extract(hour FROM observed_at) IN (3,4)) AS difference
    FROM valid_sample WHERE observed_at < '2024-01-08' GROUP BY site
), pairs AS (
    SELECT a.batch_id, b.batch_id AS other_batch, a.received_at, b.received_at AS other_received,
           a.temperature_c IS DISTINCT FROM b.temperature_c AS conflicting, a.sensor_code,
           coalesce(a.temperature_c BETWEEN -40 AND 85 AND a.battery_pct BETWEEN 0 AND 100, false) AS valid_a,
           coalesce(b.temperature_c BETWEEN -40 AND 85 AND b.battery_pct BETWEEN 0 AND 100, false) AS valid_b
    FROM telemetry.readings_raw a JOIN telemetry.readings_raw b
      ON b.ingestion_id=a.ingestion_id+1 AND a.ingestion_id%2=0 AND b.source_event_id=a.source_event_id
    WHERE a.observed_at < '2024-01-08'
), windows AS (
    SELECT interval '1 hour' AS width UNION ALL SELECT interval '1 day' UNION ALL SELECT interval '7 days'
), checks(name, ok) AS (
    VALUES
    ('T01–T02: received inventory and delay strata', (SELECT count(DISTINCT site)=4
        AND bool_or(delay>60) AND bool_or(delay<=60) FROM valid_sample)),
    ('T03–T06: valid observations below and above the limits, gaps at both edges and inside the grid',
        (SELECT bool_or(temperature_c<min_temperature) AND bool_or(temperature_c>max_temperature) FROM valid_sample)
        AND NOT EXISTS (SELECT FROM valid_sample WHERE
            (sensor_code='S0001' AND observed_at<'2024-01-01 01:00+00') OR
            (sensor_code='S0003' AND observed_at>='2024-01-03' AND observed_at<'2024-01-03 06:00+00'))
        AND NOT EXISTS (SELECT FROM telemetry.readings_raw r JOIN lab.dataset d ON d.domain='telemetry'
            WHERE r.sensor_code='S0002' AND r.observed_at >= '2024-01-01'::timestamptz
                  + ((d.manifest#>>'{dimensions,slots}')::int-4) * interval '15 minutes')),
    ('T07, T09: unequal nonempty samples within an installation',
        EXISTS (SELECT FROM daily WHERE observations>=10 GROUP BY site,day HAVING min(observations)<max(observations))),
    ('T08: a physically valid excursion with sufficient trailing reference',
        EXISTS (SELECT FROM valid_sample v
                CROSS JOIN LATERAL (SELECT count(*) AS n, avg(temperature_c) AS mean, stddev_samp(temperature_c) AS sd
                    FROM valid_sample h WHERE h.sensor_code=v.sensor_code
                    AND h.observed_at>=v.observed_at-interval '24 hours' AND h.observed_at<v.observed_at) ref
                WHERE v.temperature_c>40 AND v.observed_at BETWEEN '2024-01-02' AND '2024-01-03'
                    AND n>=20 AND sd>0 AND v.temperature_c>mean+3*sd)),
    ('T10: all three historical intervals contain eligible observations',
        NOT EXISTS (SELECT FROM windows WHERE NOT EXISTS (
            SELECT FROM valid_sample WHERE observed_at>='2024-01-02' AND observed_at<'2024-01-02'::timestamptz+width))),
    ('T11: a source event spans two batches', EXISTS (SELECT FROM pairs WHERE batch_id<>other_batch)),
    ('T12, T16: retransmission, tied conflict, reverse arrival and invalid canonical with a valid alternative',
        (SELECT bool_or(NOT conflicting) AND bool_or(conflicting AND received_at=other_received)
            AND bool_or(conflicting AND received_at>other_received)
            AND bool_or(conflicting AND received_at<=other_received AND NOT valid_a AND valid_b AND sensor_code<>'UNKNOWN')
         FROM pairs)),
    ('T13: diurnal thermal cycle in all installations',
        (SELECT count(*)=4 AND bool_and(difference BETWEEN 12 AND 20) FROM thermal_cycle)),
    ('T14: gains after one hour and observations unavailable at six hours',
        (SELECT bool_or(delay<=60) AND bool_or(delay>60 AND delay<=360) AND bool_or(delay>360)
         FROM valid_sample WHERE observed_at<'2024-01-08')),
    ('T15: same sensor has at least three sufficiently covered days and holdout intervals',
        EXISTS (SELECT FROM daily WHERE day<'2024-01-08' AND observations>=82 AND six_hours>=18
                GROUP BY sensor_code HAVING count(*)>=3)),
    ('T17 medium/large: four installations with 14 eligible days and exposure variation',
        (SELECT manifest->>'scale'='small' FROM lab.dataset WHERE domain='telemetry') OR
        (SELECT count(*)=4 FROM (SELECT site FROM site_daily WHERE exposed BETWEEN 1 AND observations-1
             GROUP BY site HAVING count(*)=14 AND min(exposed*1.0/observations)<max(exposed*1.0/observations)) sites)),
    ('T18: valid neighboring sensors during the six-hour outage',
        EXISTS (SELECT FROM valid_sample WHERE site='Site-3' AND observed_at>='2024-01-03' AND observed_at<'2024-01-03 06:00+00')),
    ('T19: at least one nonempty batch with no replay yet',
        EXISTS (SELECT FROM telemetry.readings_raw GROUP BY batch_id HAVING batch_id<>1 AND count(*)>0))
)
SELECT name FROM checks WHERE ok IS DISTINCT FROM true;
ROLLBACK;
