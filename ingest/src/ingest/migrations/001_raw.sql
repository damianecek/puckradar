-- IF NOT EXISTS: databases created by the old db/init script already have these objects,
-- so this migration just records them. The index name is the one Postgres generated there.
CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.api_responses (
    id BIGSERIAL PRIMARY KEY,
    endpoint TEXT NOT NULL,
    url TEXT NOT NULL,
    http_status INT NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    payload JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS api_responses_endpoint_fetched_at_idx
    ON raw.api_responses (endpoint, fetched_at DESC);
