CREATE SCHEMA infra;

CREATE TABLE infra.hosts (
    host_id integer PRIMARY KEY,
    zone text NOT NULL,
    cpu_mcpu integer NOT NULL CHECK (cpu_mcpu > 0),
    memory_mib integer NOT NULL CHECK (memory_mib > 0)
);

CREATE TABLE infra.services (
    service_id integer PRIMARY KEY,
    name text NOT NULL UNIQUE
);

CREATE TABLE infra.allocations (
    allocation_id integer PRIMARY KEY,
    host_id integer NOT NULL REFERENCES infra.hosts,
    service_id integer NOT NULL REFERENCES infra.services,
    cpu_limit_mcpu integer NOT NULL CHECK (cpu_limit_mcpu > 0),
    memory_limit_mib integer NOT NULL CHECK (memory_limit_mib > 0),
    UNIQUE (host_id, service_id)
);

CREATE TABLE infra.samples (
    allocation_id integer NOT NULL REFERENCES infra.allocations,
    observed_at timestamptz NOT NULL,
    offered_rps integer NOT NULL CHECK (offered_rps > 0),
    served_rps integer NOT NULL CHECK (served_rps BETWEEN 0 AND offered_rps),
    cpu_mcpu integer NOT NULL CHECK (cpu_mcpu >= 0),
    memory_mib integer NOT NULL CHECK (memory_mib > 0),
    latency_ms integer CHECK (latency_ms > 0),
    PRIMARY KEY (allocation_id, observed_at),
    CHECK ((served_rps = 0) = (latency_ms IS NULL))
);

CREATE TABLE infra.probes (
    allocation_id integer NOT NULL REFERENCES infra.allocations,
    observed_at timestamptz NOT NULL,
    available boolean NOT NULL,
    PRIMARY KEY (allocation_id, observed_at)
);

CREATE TABLE infra.incidents (
    allocation_id integer NOT NULL REFERENCES infra.allocations,
    started_at timestamptz NOT NULL,
    ended_at timestamptz NOT NULL CHECK (ended_at > started_at),
    kind text NOT NULL CHECK (kind IN ('saturation','outage')),
    PRIMARY KEY (allocation_id, started_at)
);
