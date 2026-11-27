-- Maintenance only. Report IDs missing data prerequisites, without student results.
WITH series AS (
    SELECT p.point_id, p.location, (l.observed_at AT TIME ZONE 'UTC')::date AS day,
           l.observed_at, l.level_m, p.bottom_depth_m+l.level_m-11 AS clearance,
           s.speed_m_s, s.direction_deg, d.direction_deg AS deep_direction,
           d.speed_m_s AS deep_speed,
           lag(s.direction_deg) OVER w AS previous,
           lag(d.direction_deg) OVER w AS deep_previous,
           lead(l.level_m) OVER w AS next_level
    FROM ocean.points p JOIN ocean.levels l USING (point_id)
    JOIN ocean.currents s ON s.point_id=p.point_id AND s.depth_m=2 AND s.observed_at=l.observed_at
    JOIN ocean.currents d ON d.point_id=p.point_id AND d.depth_m=8 AND d.observed_at=l.observed_at
    WINDOW w AS (PARTITION BY p.point_id ORDER BY l.observed_at)
), daily AS (
    SELECT point_id, location, day, count(*) AS samples, min(level_m) AS low, max(level_m) AS high,
        count(*) FILTER (WHERE level_m=0 AND next_level<0) AS descending,
        count(*) FILTER (WHERE level_m=0 AND next_level>0) AS ascending,
        count(DISTINCT floor(mod(direction_deg+45,360)/90)) AS sectors,
        count(*) FILTER (WHERE previous=359 AND direction_deg=0) AS wraps,
        count(*) FILTER (WHERE deep_previous=359 AND deep_direction=0) AS deep_wraps,
        min(speed_m_s) AS slow, max(speed_m_s) AS fast,
        min(clearance) AS least_clearance, max(clearance) AS most_clearance,
        count(*) FILTER (WHERE direction_deg<>deep_direction) AS distinct_headings,
        count(*) FILTER (WHERE deep_speed < speed_m_s) AS weaker,
        count(*) FILTER (WHERE mod(extract(epoch FROM observed_at),21600) IN (0,3600,7200)) AS coarse,
        count(*) FILTER (WHERE extract(hour FROM observed_at AT TIME ZONE 'UTC') < 12) AS two_shifts
    FROM series GROUP BY point_id, location, day
), differences AS (
    SELECT pm.transect, min(m.level_m-i.level_m) AS lowest, max(m.level_m-i.level_m) AS highest
    FROM series m JOIN ocean.points pm ON pm.point_id=m.point_id
    JOIN ocean.points pi ON pi.transect=pm.transect AND pi.location='inner'
    JOIN series i ON i.point_id=pi.point_id AND i.observed_at=m.observed_at
    WHERE m.location='mouth' AND m.day=DATE '2024-01-02' GROUP BY pm.transect
), windows AS (
    SELECT point_id, observed_at - row_number() OVER (PARTITION BY point_id ORDER BY observed_at)
                                      * interval '2 min' AS start_group
    FROM series WHERE location='inner' AND day=DATE '2024-01-02' AND clearance>=0.5 AND speed_m_s<=0.65
), viable AS (
    SELECT point_id FROM windows GROUP BY point_id, start_group HAVING count(*)>=15
), checks(id, ok) AS (
    VALUES
    ('O01', (SELECT count(*)=4*(SELECT count(*) FROM ocean.points) AND bool_and(samples=720) FROM daily)),
    ('O02', (SELECT bool_and(low<0 AND high>0) FROM daily WHERE day='2024-01-02')),
    ('O03', (SELECT bool_and(sectors=4) FROM daily WHERE day='2024-01-01')),
    ('O04', (SELECT bool_and(lowest<0 AND highest>0) AND count(*)=(SELECT count(*) FROM ocean.points WHERE location='mouth') FROM differences)),
    ('O05', (SELECT bool_and(ascending>=1 AND descending>=1) FROM daily)),
    ('O06', (SELECT bool_and(slow<0.68 AND fast>0.68) FROM daily WHERE location='channel')),
    ('O07', (SELECT bool_and(wraps>=1 AND deep_wraps>=1) FROM daily WHERE location='mouth')),
    ('O08', (SELECT bool_and(distinct_headings>0 AND samples=720) FROM daily WHERE day='2024-01-03')),
    ('O09', (SELECT bool_and(least_clearance<0.5 AND most_clearance>0.5) FROM daily WHERE location='inner')),
    ('O10', (SELECT bool_and(ascending>=1 AND descending>=1 AND samples=720) FROM daily)),
    ('O11', (SELECT bool_and(sectors=4 AND CASE WHEN location='mouth' THEN fast=slow ELSE fast>slow END)
                    FROM daily WHERE day='2024-01-01')),
    ('O12', (SELECT bool_and(two_shifts=360 AND sectors=4) FROM daily WHERE location='mouth' AND day='2024-01-02')),
    ('O13', (SELECT bool_and(coarse=12 AND samples=720 AND high>low) FROM daily WHERE day='2024-01-02')),
    ('O14', (SELECT bool_and(high>low AND samples=720 AND ascending>=1 AND descending>=1) FROM daily)),
    ('O15', (SELECT bool_and(distinct_headings>0 AND weaker>0 AND samples=720) FROM daily)),
    ('O16', (SELECT bool_and(sectors=4 AND CASE WHEN location='mouth' THEN fast=slow ELSE fast>slow END) FROM daily)),
    ('O17', (SELECT count(DISTINCT point_id)=(SELECT count(*) FROM ocean.points WHERE location='inner') FROM viable))
)
SELECT id FROM checks WHERE ok IS DISTINCT FROM true ORDER BY id;
