SELECT count(*) AS events, sum(response_bytes) AS response_bytes
FROM benchmark.events
WHERE account_id = {account_id}
