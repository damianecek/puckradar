"""Runs against a throwaway database (POSTGRES_TEST_DB, default puckradar_test), never the real
one; its raw schema and schema_migrations table are dropped. Skipped without POSTGRES_USER."""

import os
from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from psycopg import sql

from ingest.migrate import migrate, migrations

TEST_DB = os.getenv("POSTGRES_TEST_DB", "puckradar_test")

pytestmark = pytest.mark.skipif(
    "POSTGRES_USER" not in os.environ, reason="needs Postgres (load .env)"
)


def _connect(dbname: str) -> psycopg.Connection[Any]:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=dbname,
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        autocommit=True,
    )


@pytest.fixture
def conn() -> Iterator[psycopg.Connection[Any]]:
    if os.getenv("POSTGRES_DB") == TEST_DB:
        raise RuntimeError("POSTGRES_TEST_DB must not be the real database")
    with _connect(os.getenv("POSTGRES_DB", "postgres")) as admin:
        exists = admin.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB,))
        if exists.fetchone() is None:
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TEST_DB)))
    with _connect(TEST_DB) as conn:
        conn.execute("DROP SCHEMA IF EXISTS raw CASCADE")
        conn.execute("DROP TABLE IF EXISTS public.schema_migrations")
        yield conn


def indexes(conn: psycopg.Connection[Any]) -> list[str]:
    rows = conn.execute(
        "SELECT indexname FROM pg_indexes WHERE schemaname = 'raw' ORDER BY 1"
    ).fetchall()
    return [row[0] for row in rows]


def test_files_are_numbered_in_order() -> None:
    versions = [version for version, _, _ in migrations()]
    assert versions == sorted(versions)
    assert versions[0] == 1


def test_fresh_database(conn: psycopg.Connection[Any]) -> None:
    names = [name for _, name, _ in migrations()]
    assert migrate(conn) == names
    conn.execute(
        "INSERT INTO raw.api_responses (endpoint, url, http_status, payload) "
        "VALUES ('/x', 'https://x/x', 200, '{}')"
    )
    assert migrate(conn) == []  # second run: nothing to do
    applied = conn.execute("SELECT name FROM public.schema_migrations ORDER BY version")
    assert [row[0] for row in applied] == names


def test_adopts_database_from_old_init_script(conn: psycopg.Connection[Any]) -> None:
    # what db/init/001_raw.sql created before migrations existed
    conn.execute(
        """
        CREATE SCHEMA raw;
        CREATE TABLE raw.api_responses (
            id BIGSERIAL PRIMARY KEY,
            endpoint TEXT NOT NULL,
            url TEXT NOT NULL,
            http_status INT NOT NULL,
            fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            payload JSONB NOT NULL
        );
        CREATE INDEX ON raw.api_responses (endpoint, fetched_at DESC);
        INSERT INTO raw.api_responses (endpoint, url, http_status, payload)
        VALUES ('/x', 'https://x/x', 200, '{}');
        """
    )
    before = indexes(conn)
    assert "001_raw.sql" in migrate(conn)
    assert indexes(conn) == before  # no duplicate index
    assert conn.execute("SELECT count(*) FROM raw.api_responses").fetchone() == (1,)
