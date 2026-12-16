"""Database access: a connection pool over the marts (read only) and shared dependencies."""

import os
from collections.abc import Iterator
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import DictRow, dict_row
from psycopg_pool import ConnectionPool

Conn = psycopg.Connection[DictRow]


def conninfo() -> str:
    return psycopg.conninfo.make_conninfo(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


pool: ConnectionPool[Conn] | None = None


def open_pool() -> None:
    global pool
    pool = ConnectionPool(
        conninfo(),
        connection_class=psycopg.Connection[DictRow],
        kwargs={"row_factory": dict_row, "autocommit": True},
        min_size=1,
        max_size=10,
    )


def close_pool() -> None:
    if pool is not None:
        pool.close()


def get_conn() -> Iterator[Conn]:
    """FastAPI dependency: one pooled connection per request."""
    assert pool is not None, "pool not opened (app lifespan)"
    with pool.connection() as conn:
        yield conn


def today_ny() -> date:
    """FastAPI dependency: today on the NHL's calendar (New York time)."""
    return datetime.now(UTC).astimezone(ZoneInfo("America/New_York")).date()


def current_season(conn: Conn) -> int | None:
    row = conn.execute("select max(season) as season from marts.games").fetchone()
    return None if row is None else row["season"]
