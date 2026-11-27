SELECT event_id, observed_at, latency_ms, response_bytes
FROM benchmark.events
WHERE account_id = {account_id}
ORDER BY observed_at DESC, event_id DESC
LIMIT 50
