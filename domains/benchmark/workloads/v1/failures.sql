SELECT event_id, observed_at, latency_ms
FROM benchmark.events
WHERE failed
  AND observed_at >= timestamptz '2024-01-01 00:00+00'
  AND observed_at < timestamptz '2024-01-01 00:30+00'
ORDER BY observed_at, event_id
