CREATE INDEX events_account_recent_idx ON benchmark.events (account_id, observed_at DESC, event_id DESC);
CREATE INDEX events_time_idx ON benchmark.events (observed_at);
CREATE INDEX events_failures_time_idx ON benchmark.events (observed_at, event_id) WHERE failed;
