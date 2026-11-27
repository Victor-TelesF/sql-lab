-- Return only IDs whose data prerequisites fail. Only temporary data is written.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL statement_timeout = '120s';

-- Statistics on station-days let PostgreSQL plan the cross-station pairings.
CREATE TEMP TABLE weather_population_days ON COMMIT DROP AS
    SELECT station_id, setting, day, extract(year FROM day)::int AS year,
           extract(month FROM day)::int AS month, count(*) AS received,
           count(*) FILTER (WHERE quality<>'temperature_error') AS temperatures,
           count(precipitation_mm) AS rain_intervals, sum(precipitation_mm) >= 1 AS wet,
           count(*) FILTER (WHERE hour IN (12,14,16) AND quality<>'temperature_error') AS afternoon,
           max(temperature_c) FILTER (WHERE quality<>'temperature_error') AS high,
           max(temperature_c) FILTER (WHERE quality<>'temperature_error' AND hour%4=0) AS four_hour_high,
           max(temperature_c) FILTER (WHERE quality<>'temperature_error' AND hour%6=0) AS six_hour_high
    FROM weather.observations o JOIN weather.stations s USING (station_id)
    CROSS JOIN LATERAL (SELECT observed_at AT TIME ZONE INTERVAL '-03:00' AS local_time) clock
    CROSS JOIN LATERAL (SELECT local_time::date AS day, extract(hour FROM local_time)::int AS hour) calendar
    GROUP BY station_id, setting, day;
ANALYZE weather_population_days;

WITH readings AS (
    SELECT o.*, s.setting, clock.local_time::date AS day, clock.local_time,
           extract(hour FROM clock.local_time)::int AS hour,
           extract(year FROM clock.local_time)::int AS year,
           extract(month FROM clock.local_time)::int AS month
    FROM weather.observations o JOIN weather.stations s USING (station_id)
    CROSS JOIN LATERAL (SELECT observed_at AT TIME ZONE INTERVAL '-03:00' AS local_time) clock
), daily AS NOT MATERIALIZED (
    SELECT * FROM weather_population_days
), rain_pairs AS (
    SELECT c.station_id AS coast, i.station_id AS interior, c.day, c.year, c.month, c.wet AS coast_wet, i.wet AS interior_wet
    FROM daily c JOIN daily i USING (day)
    WHERE c.setting='coast' AND i.setting='interior' AND c.rain_intervals=12 AND i.rain_intervals=12
      AND c.year IN (2023,2024) AND i.year IN (2023,2024)
), rain_blocks AS (
    SELECT station_id, month, count(*) AS blocks FROM (
        SELECT station_id, month, day-lag(day, 2) OVER (PARTITION BY station_id, month ORDER BY day) AS span
        FROM daily WHERE setting='coast' AND year=2024 AND rain_intervals=12
    ) complete WHERE span=2 GROUP BY station_id, month
), ongoing_rain AS (
    SELECT setting, local_time, precipitation_mm,
           lag(local_time) OVER station_time AS previous_at,
           lag(precipitation_mm) OVER station_time AS previous_rain
    FROM readings WHERE year=2024 AND month BETWEEN 10 AND 12
    WINDOW station_time AS (PARTITION BY station_id ORDER BY local_time)
), matched_rain AS (
    SELECT station_id, setting, year, precipitation_mm, count(*) OVER (PARTITION BY local_time) AS available
    FROM readings
    WHERE year IN (2024,2025) AND month BETWEEN 9 AND 11 AND hour IN (8,10,12) AND precipitation_mm IS NOT NULL
), matched_temperature AS (
    SELECT hour, count(*) AS common_days FROM (
        SELECT local_time, hour
        FROM readings WHERE setting IN ('plateau','highland') AND year=2024 AND month=7
          AND hour IN (6,14) AND quality<>'temperature_error'
        GROUP BY local_time, hour HAVING count(*)=(SELECT count(*) FROM weather.stations WHERE setting IN ('plateau','highland'))
    ) common_times GROUP BY hour
), station_count AS (
    SELECT count(*) AS total, count(*) FILTER (WHERE setting='coast') AS coastal,
           max(elevation_m) FILTER (WHERE setting='plateau') AS highest_plateau,
           min(elevation_m) FILTER (WHERE setting='highland') AS lowest_highland
    FROM weather.stations
), checks(id, ok) AS (
    VALUES
    ('M01', (SELECT count(DISTINCT setting)=4 AND count(DISTINCT elevation_m)>1 FROM weather.stations)),
    ('M02', (SELECT count(DISTINCT station_id)=(SELECT total FROM station_count)
                 AND count(*) FILTER (WHERE day=DATE '2024-02-29')=(SELECT total FROM station_count)
                 AND bool_or(temperatures<received) AND bool_or(rain_intervals<received) AND bool_or(received<12)
             FROM daily WHERE year=2024 AND month=2)),
    ('M03', (SELECT count(*)=(SELECT coastal*2 FROM station_count) AND min(days)>=20
                 AND min(wet_days)>0 AND min(dry_days)>0 FROM (
                 SELECT station_id, count(*) AS days, count(*) FILTER (WHERE wet) AS wet_days,
                        count(*) FILTER (WHERE NOT wet) AS dry_days
                 FROM daily WHERE year=2024 AND month=1 AND setting IN ('coast','interior') AND rain_intervals=12
                 GROUP BY station_id
             ) station_days)),
    ('M04', (SELECT count(*)=(SELECT total FROM station_count) AND min(days)>=3 FROM (
                 SELECT station_id, count(*) AS days FROM daily WHERE year=2024 AND month=6 AND temperatures=12
                 GROUP BY station_id
             ) complete)),
    ('M05', (SELECT count(*)=(SELECT total*6 FROM station_count) AND min(days)>=59 FROM (
                 SELECT station_id, year, month IN (1,2) AS warm, count(*) AS days
                 FROM daily WHERE month IN (1,2,6,7) AND temperatures>=10 GROUP BY station_id, year, warm
             ) seasons)),
    ('M06', (SELECT count(*)=(SELECT coastal FROM station_count) AND min(days)=7 FROM (
                 SELECT station_id, count(*) AS days FROM daily WHERE setting='interior'
                    AND day BETWEEN DATE '2025-02-10' AND DATE '2025-02-16' AND afternoon=3 AND high>=37
                 GROUP BY station_id
             ) episodes)),
    ('M07', (SELECT count(*)=(SELECT coastal*coastal FROM station_count) AND min(days)>=300
                 AND min(outcomes)=4 FROM (
                 SELECT coast, interior, count(*) AS days, count(DISTINCT (coast_wet, interior_wet)) AS outcomes
                 FROM rain_pairs WHERE year=2024 GROUP BY coast, interior
             ) paired)),
    ('M08', (SELECT count(*)=(SELECT coastal*12 FROM station_count) AND min(blocks)>=2 FROM rain_blocks)),
    ('M09', (SELECT count(*)=2 AND min(common_days)>=25 FROM matched_temperature)
             AND (SELECT lowest_highland>highest_plateau FROM station_count)),
    ('M10', (SELECT count(*)=8 AND min(samples)>=10 FROM (
                 SELECT setting, precipitation_mm>0 AS raining, count(*) AS samples FROM ongoing_rain
                 WHERE local_time-previous_at=interval '2 hours' AND previous_rain=0 AND precipitation_mm IS NOT NULL
                 GROUP BY setting, raining
             ) transitions)),
    ('M11', (SELECT count(*)=(SELECT total*2*2*12 FROM station_count) AND min(samples)>=50 FROM (
                 SELECT station_id, year, month IN (1,2) AS warm, hour, count(*) AS samples FROM readings
                 WHERE year IN (2023,2024) AND month IN (1,2,6,7) AND quality<>'temperature_error'
                 GROUP BY station_id, year, warm, hour
             ) profiles)),
    ('M12', (SELECT count(*)=(SELECT total FROM station_count) AND min(hours)>=3 FROM (
                 SELECT station_id, count(*) AS hours FROM (
                     SELECT station_id, hour FROM readings WHERE year=2024 AND month<=3 AND quality<>'temperature_error'
                     GROUP BY station_id, hour
                     HAVING count(*) FILTER (WHERE precipitation_mm>0)>=5 AND count(*) FILTER (WHERE precipitation_mm=0)>=5
                        AND count(DISTINCT temperature_c)>1 AND count(DISTINCT relative_humidity_pct)>1
                 ) compared GROUP BY station_id
             ) stations)),
    ('M13', (SELECT count(*)=(SELECT coastal*coastal*2 FROM station_count) AND min(days)>=145
                 AND min(disagreements)>=5 FROM (
                 SELECT coast, interior, month<=3 AS warm, count(*) AS days,
                        count(*) FILTER (WHERE coast_wet<>interior_wet) AS disagreements
                 FROM rain_pairs WHERE year IN (2023,2024) AND (month<=3 OR month BETWEEN 6 AND 8)
                 GROUP BY coast, interior, warm
             ) paired)),
    ('M14', (SELECT count(*)=(SELECT total*3 FROM station_count) AND bool_and(days=CASE year WHEN 2024 THEN 29 ELSE 28 END)
             FROM (
                 SELECT station_id, year, count(*) AS days FROM daily WHERE month=2 AND afternoon=3 GROUP BY station_id, year
             ) february)),
    ('M15', (SELECT count(*)=(SELECT coastal*2 FROM station_count)
                 AND min(wet)>=15 AND min(dry)>=15 FROM (
                 SELECT station_id, year, count(*) FILTER (WHERE precipitation_mm>0) AS wet,
                        count(*) FILTER (WHERE precipitation_mm=0) AS dry
                 FROM matched_rain WHERE setting='coast' AND available>=2 GROUP BY station_id, year
             ) eligible)),
    ('M16', (SELECT count(*)=(SELECT total FROM station_count) AND min(days)>=24 AND min(lost_days)>0 AND sum(changes)>0 FROM (
                 SELECT station_id, count(*) AS days, count(*) FILTER (WHERE high>least(four_hour_high,six_hour_high)) AS lost_days,
                        count(*) FILTER (WHERE high>=37 AND least(four_hour_high,six_hour_high)<37) AS changes
                 FROM daily WHERE year=2025 AND month=2 AND temperatures=12 GROUP BY station_id
             ) reduced)),
    ('M17', (SELECT count(DISTINCT setting)=4
                 AND count(*) FILTER (WHERE station_id=2 AND day=DATE '2025-02-12' AND quality='temperature_error')=1
                 AND count(*) FILTER (WHERE station_id=2 AND day=DATE '2025-02-12' AND quality='ok' AND temperature_c>=37)>0
                 AND count(*) FILTER (WHERE setting='coast' AND precipitation_mm>0)>0
             FROM readings WHERE day BETWEEN DATE '2025-02-10' AND DATE '2025-02-16')),
    ('M18', (SELECT count(DISTINCT setting)=4 AND sum(received)<(SELECT total FROM station_count)*28*12
                 AND sum(temperatures)<sum(received) AND sum(rain_intervals)<sum(received)
             FROM daily WHERE year=2025 AND month=2))
)
SELECT id FROM checks WHERE ok IS DISTINCT FROM true ORDER BY id;

ROLLBACK;
