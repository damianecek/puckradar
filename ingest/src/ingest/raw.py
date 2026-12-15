"""Append-only store for raw NHL API responses (raw.api_responses)."""

import os
from typing import Any

import httpx
import psycopg
from psycopg.types.json import Jsonb

Row = tuple[str, httpx.Response]  # (endpoint, response)


def connect() -> psycopg.Connection[Any]:
    """One connection per run. autocommit=True so each `conn.transaction()` is a real
    transaction that commits on exit (otherwise the first query opens an implicit transaction
    and every block becomes a savepoint committed only at the very end)."""
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        autocommit=True,
    )


def save_rows(conn: psycopg.Connection[Any], rows: list[Row]) -> None:
    """Insert all rows in one transaction: all or nothing."""
    with conn.transaction():
        for endpoint, response in rows:
            conn.execute(
                """
                INSERT INTO raw.api_responses (endpoint, url, http_status, payload)
                VALUES (%s, %s, %s, %s)
                """,
                (endpoint, str(response.url), response.status_code, Jsonb(response.json())),
            )


def stored_game_ids(conn: psycopg.Connection[Any]) -> set[int]:
    """Ids of games whose play-by-play and boxscore are both stored."""
    rows = conn.execute(
        r"""
        SELECT substring(endpoint FROM '^/v1/gamecenter/(\d+)/')::bigint
        FROM raw.api_responses
        WHERE endpoint LIKE '/v1/gamecenter/%'
        GROUP BY 1
        HAVING count(DISTINCT endpoint) = 2
        """
    ).fetchall()
    return {int(row[0]) for row in rows}
