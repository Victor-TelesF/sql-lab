-- Maintenance checks. Return IDs only when the required population is absent.
WITH intervals AS (
    SELECT p.*, s.offered_rps, s.served_rps, s.cpu_mcpu, s.latency_ms,
           a.host_id, a.cpu_limit_mcpu, v.name, p.observed_at::date AS day
    FROM infra.probes p JOIN infra.allocations a USING (allocation_id)
    JOIN infra.services v USING (service_id)
    LEFT JOIN infra.samples s USING (allocation_id,observed_at)
), days AS (
    SELECT allocation_id, name, day, count(*) AS slots, count(served_rps) AS measured,
           count(*) FILTER (WHERE NOT available) AS down,
           count(*) FILTER (WHERE latency_ms>100) AS slow,
           count(*) FILTER (WHERE served_rps<>offered_rps) AS shortfall
    FROM intervals GROUP BY allocation_id,name,day
), hosts AS (
    SELECT h.host_id,h.cpu_mcpu-sum(a.cpu_limit_mcpu) AS free_cpu,
           h.memory_mib-sum(a.memory_limit_mib) AS free_memory
    FROM infra.hosts h JOIN infra.allocations a USING (host_id) GROUP BY h.host_id
), gaps AS (
    SELECT allocation_id, count(*) FILTER (WHERE offered_rps IS NULL AND available) AS lost,
           count(offered_rps) AS peers
    FROM intervals WHERE observed_at::time=time '02:15' GROUP BY allocation_id
), checks(id, ok) AS (
    VALUES
    ('I01',(SELECT bool_and(free_cpu=1000 AND free_memory=2048) FROM hosts)),
    ('I02',(SELECT count(served_rps)=16*(SELECT count(*) FROM infra.allocations)
            FROM intervals WHERE day='2024-01-01' AND observed_at::time >= '08:00' AND observed_at::time < '12:00')),
    ('I03',(SELECT min(down)=0 AND max(down)=2 AND min(slots)=96 FROM days)),
    ('I04',(SELECT bool_and(lost=1) FROM gaps)),
    ('I05',(SELECT bool_and(measured=CASE WHEN day='2024-01-02' THEN 95 ELSE 96 END) FROM days)),
    ('I06',(SELECT bool_and(CASE WHEN name='api' THEN shortfall=4 ELSE shortfall=down END) FROM days)),
    ('I07',(SELECT bool_and(n=12 AND lo<50 AND hi>100) FROM (
            SELECT i.allocation_id,i.started_at,count(s.latency_ms) n,min(s.latency_ms) lo,max(s.latency_ms) hi
            FROM infra.incidents i LEFT JOIN infra.samples s ON s.allocation_id=i.allocation_id
            AND s.observed_at>=i.started_at-interval '1 hour' AND s.observed_at<i.ended_at+interval '1 hour'
            WHERE i.kind='saturation' GROUP BY i.allocation_id,i.started_at) refs)),
    ('I08',(SELECT bool_and(min_rate<max_rate AND min_latency<max_latency) FROM (
            SELECT name,min(served_rps) min_rate,max(served_rps) max_rate,min(latency_ms) min_latency,
                   max(latency_ms) max_latency FROM intervals WHERE day='2024-01-04' GROUP BY name) weights)),
    ('I09',(SELECT count(DISTINCT host_id)=(SELECT count(*) FROM hosts)
            FROM intervals WHERE NOT available AND observed_at=timestamptz '2024-01-04 03:15+00')),
    ('I10',(SELECT count(*)=28*(SELECT count(*) FROM hosts) AND
                   bool_and(resources=2 AND api_limited AND other_idle AND free_cpu>0)
            FROM (SELECT host_id,observed_at,count(cpu_mcpu) AS resources,
                         bool_or(cpu_mcpu=cpu_limit_mcpu) FILTER (WHERE name='api') AS api_limited,
                         bool_or(cpu_mcpu<cpu_limit_mcpu) FILTER (WHERE name='ledger') AS other_idle
                  FROM intervals GROUP BY host_id,observed_at
                  HAVING bool_or(name='api' AND offered_rps>served_rps)) peak JOIN hosts USING (host_id))),
    ('I11',(SELECT bool_or(down=2 AND slow=0) AND bool_or(down=0 AND slow=4) AND bool_or(measured<slots) FROM days)),
    ('I12',(SELECT bool_and(n=7 AND last_day=96 AND prior_day=96) FROM (
            SELECT allocation_id,count(*) n,max(measured) FILTER (WHERE day='2024-01-07') last_day,
                   max(measured) FILTER (WHERE day='2024-01-06') prior_day FROM days GROUP BY allocation_id) history)),
    ('I13',(SELECT bool_and(low_band<high_band AND high_band IS NOT NULL) FROM (
            SELECT allocation_id,day,max(offered_rps) FILTER (WHERE latency_ms<50) low_band,
                   min(offered_rps) FILTER (WHERE latency_ms>100) high_band
            FROM intervals WHERE name='api' GROUP BY allocation_id,day) bands)),
    ('I14',(SELECT bool_and(n=24 AND deficits=1) FROM (
            SELECT allocation_id,extract(minute FROM observed_at),count(offered_rps) n,
                   count(*) FILTER (WHERE offered_rps>served_rps) deficits FROM intervals
            WHERE day='2024-01-01' AND name='api' GROUP BY 1,2) phases)),
    ('I15',(SELECT bool_and(lost=1 AND peers=6) FROM gaps)),
    ('I16',(SELECT bool_or(NOT available) AND bool_or(available AND offered_rps IS NULL)
            AND bool_or(available AND latency_ms>100) FROM intervals)),
    ('I17',(SELECT bool_and(extra>0 AND extra<=free_cpu) FROM (
            SELECT host_id,max(20*offered_rps-cpu_limit_mcpu) AS extra
            FROM intervals WHERE name='api' AND day='2024-01-01' GROUP BY host_id) needs JOIN hosts USING (host_id)))
)
SELECT id FROM checks WHERE ok IS DISTINCT FROM true ORDER BY id;
