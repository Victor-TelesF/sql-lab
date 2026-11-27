WITH config AS (
    SELECT (manifest #>> '{dimensions,events}')::bigint AS events
    FROM lab.dataset WHERE domain='benchmark'
), counts AS (
    SELECT a.account_id, count(e.event_id) AS total
    FROM benchmark.accounts a LEFT JOIN benchmark.events e USING (account_id)
    GROUP BY a.account_id
), first_hour AS (
    SELECT account_id, count(*) AS total
    FROM benchmark.events WHERE observed_at < '2024-01-01 01:00+00'
    GROUP BY account_id
), windows AS (
    SELECT count(*) FILTER (WHERE observed_at < '2024-01-01 00:01+00') AS minute,
           count(*) FILTER (WHERE observed_at < '2024-01-01 00:10+00') AS first_window,
           count(*) FILTER (WHERE observed_at >= '2024-01-01 00:20+00'
                            AND observed_at < '2024-01-01 00:30+00') AS second_window,
           count(DISTINCT account_id) FILTER (WHERE observed_at < '2024-01-01 00:10+00') AS first_accounts,
           count(DISTINCT account_id) FILTER (WHERE observed_at >= '2024-01-01 00:20+00'
                                              AND observed_at < '2024-01-01 00:30+00') AS second_accounts,
           count(*) FILTER (WHERE failed AND observed_at >= '2024-01-01 00:28+00'
                            AND observed_at < '2024-01-01 00:32+00') AS boundary_failures,
           count(*) FILTER (WHERE failed) AS day_failures,
           count(*) FILTER (WHERE response_bytes>0) AS day_with_bytes
    FROM benchmark.events WHERE observed_at < '2024-01-02 00:00+00'
), checks(id, ok) AS (
    SELECT check_case.* FROM config, windows,
    LATERAL (VALUES
        ('B01', (SELECT count(*)=204 AND count(*) FILTER (WHERE total=0)=1 FROM counts)),
        ('B02', (SELECT count(DISTINCT total)=4 FROM counts WHERE total>0)),
        ('B03', (SELECT max(n)=15 AND count(*)>=2 FROM (SELECT count(*) AS n
                    FROM benchmark.events WHERE account_id=2 GROUP BY observed_at) t)),
        ('B04', boundary_failures=4),
        ('B05', minute=100 AND events/100*9/10>1),
        ('B06', first_window=1000 AND second_window=1000 AND first_accounts=203 AND second_accounts=203),
        ('B08', (SELECT max(total)>100*min(total) AND min(total)>0 FROM counts WHERE account_id IN (2,5))),
        ('B10', minute>0 AND boundary_failures>0 AND events>first_window),
        ('B11', (SELECT sum(total)=6000 FROM first_hour)),
        ('B13', (SELECT count(*)=2 AND max(total)=50*min(total) FROM first_hour WHERE account_id IN (3,6))),
        ('B15', boundary_failures>0 AND EXISTS (SELECT FROM counts WHERE account_id=3 AND total>50))
    ) AS check_case(id, ok)
    UNION ALL
    SELECT check_case.* FROM config, windows,
    LATERAL (VALUES
        ('B07', day_failures=1440),
        ('B09', day_with_bytes=142560 AND EXISTS (SELECT FROM benchmark.events
                                                   WHERE observed_at='2024-01-02 00:00+00')),
        ('B12', minute=100 AND day_with_bytes+day_failures=144000),
        ('B14', day_failures>0 AND day_with_bytes>day_failures)
    ) AS check_case(id, ok) WHERE events>=500000
)
SELECT id FROM checks WHERE ok IS DISTINCT FROM true ORDER BY id;
