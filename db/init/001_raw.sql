CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE raw.api_responses (
    id BIGSERIAL PRIMARY KEY,
    endpoint TEXT NOT NULL,
    url TEXT NOT NULL,
    http_status INT NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    payload JSONB NOT NULL
);

CREATE INDEX ON raw.api_responses (endpoint, fetched_at DESC);
