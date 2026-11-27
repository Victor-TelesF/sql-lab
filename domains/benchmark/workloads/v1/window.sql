SELECT account_id, count(*) AS events, sum(response_bytes) AS response_bytes
FROM benchmark.events
WHERE observed_at >= timestamptz '2024-01-01 00:00+00'
  AND observed_at < timestamptz '2024-01-01 00:00+00' + {minutes} * interval '1 minute'
GROUP BY account_id
ORDER BY account_id
