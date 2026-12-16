"""Apply the SQL files in ingest/migrations/ that the database hasn't run yet.

Files are named NNN_description.sql and run in number order, each in its own transaction
together with its row in public.schema_migrations. Never edit a file once it is merged:
add a new one. Usage: python -m ingest.migrate
"""

import re
from importlib.resources import files
from typing import Any

import psycopg

from ingest import raw

# any constant works: it only has to differ from other advisory locks on this database
LOCK_ID = 7_265_301


def migrations() -> list[tuple[int, str, str]]:
    """(version, file name, SQL) of every migration file, in version order."""
    found = []
    for entry in files("ingest.migrations").iterdir():
        if not entry.name.endswith(".sql"):
            continue
        match = re.fullmatch(r"(\d+)_\w+\.sql", entry.name)
        if match is None:
            raise ValueError(f"migration file name must be NNN_name.sql: {entry.name}")
        found.append((int(match[1]), entry.name, entry.read_text()))
    found.sort()
    versions = [version for version, _, _ in found]
    if len(set(versions)) != len(versions):
        raise ValueError(f"duplicate migration version in {[name for _, name, _ in found]}")
    return found


def migrate(conn: psycopg.Connection[Any]) -> list[str]:
    """Apply pending migrations; returns the names applied. `conn` must be autocommit."""
    # held for the whole run, so two runs at once (e.g. two pods starting) apply each file once
    conn.execute("SELECT pg_advisory_lock(%s)", (LOCK_ID,))
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS public.schema_migrations (
                version INT PRIMARY KEY,
                name TEXT NOT NULL,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        applied = {row[0] for row in conn.execute("SELECT version FROM public.schema_migrations")}
        done = []
        for version, name, sql in migrations():
            if version in applied:
                continue
            with conn.transaction():
                conn.execute(sql)  # no params: psycopg sends it as is, many statements allowed
                conn.execute(
                    "INSERT INTO public.schema_migrations (version, name) VALUES (%s, %s)",
                    (version, name),
                )
            done.append(name)
        return done
    finally:
        conn.execute("SELECT pg_advisory_unlock(%s)", (LOCK_ID,))


def main() -> None:
    with raw.connect() as conn:
        done = migrate(conn)
    print(f"Applied: {', '.join(done)}" if done else "Up to date")


if __name__ == "__main__":
    main()
