"""Append-only store for raw NHL API responses (raw.api_responses)."""

import os

import httpx
import psycopg
from psycopg.types.json import Jsonb


def save(endpoint: str, response: httpx.Response) -> int:
    with psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    ) as conn:
        row = conn.execute(
            """
            INSERT INTO raw.api_responses (endpoint, url, http_status, payload)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (endpoint, str(response.url), response.status_code, Jsonb(response.json())),
        ).fetchone()
    assert row is not None  # RETURNING always yields one row
    return int(row[0])
