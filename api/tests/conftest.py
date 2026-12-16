"""Tests run against a throwaway database (POSTGRES_TEST_DB, default puckradar_test), never the
real one: the `db` fixture drops and recreates its `marts` schema from tests/schema.sql."""

import os
from collections.abc import Callable, Iterator
from datetime import date
from pathlib import Path
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.rows import DictRow, dict_row

from api.db import get_conn, today_ny
from api.main import app

TODAY = date(2026, 12, 16)
TEST_DB = os.getenv("POSTGRES_TEST_DB", "puckradar_test")
TABLES = [
    "teams",
    "players",
    "games",
    "schedule",
    "shots",
    "skater_game_stats",
    "goalie_game_stats",
]

Seed = Callable[[str, list[dict[str, Any]]], None]


def _connect(dbname: str) -> psycopg.Connection[DictRow]:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=dbname,
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        autocommit=True,
        row_factory=dict_row,
    )


@pytest.fixture(scope="session")
def db() -> Iterator[psycopg.Connection[DictRow]]:
    if os.getenv("POSTGRES_DB") == TEST_DB:
        raise RuntimeError("POSTGRES_TEST_DB must not be the real database")
    with _connect(os.getenv("POSTGRES_DB", "postgres")) as admin:
        exists = admin.execute("select 1 from pg_database where datname = %s", (TEST_DB,))
        if exists.fetchone() is None:
            admin.execute(sql.SQL("create database {}").format(sql.Identifier(TEST_DB)))
    with _connect(TEST_DB) as conn:
        conn.execute("drop schema if exists marts cascade")
        conn.execute((Path(__file__).parent / "schema.sql").read_text())
        yield conn


@pytest.fixture
def seed(db: psycopg.Connection[DictRow]) -> Seed:
    db.execute(
        sql.SQL("truncate {}").format(
            sql.SQL(", ").join(sql.Identifier("marts", t) for t in TABLES)
        )
    )

    def insert(table: str, rows: list[dict[str, Any]]) -> None:
        for row in rows:
            db.execute(
                sql.SQL("insert into {} ({}) values ({})").format(
                    sql.Identifier("marts", table),
                    sql.SQL(", ").join(map(sql.Identifier, row)),
                    sql.SQL(", ").join(sql.Placeholder() * len(row)),
                ),
                list(row.values()),
            )

    return insert


@pytest.fixture
def client(db: psycopg.Connection[DictRow]) -> Iterator[TestClient]:
    def conn() -> Iterator[psycopg.Connection[DictRow]]:
        yield db

    app.dependency_overrides[get_conn] = conn
    app.dependency_overrides[today_ny] = lambda: TODAY
    yield TestClient(app)
    app.dependency_overrides.clear()


BOS, TOR = 6, 10
TEAMS = [
    {"team_id": BOS, "abbrev": "BOS", "name": "Boston Bruins"},
    {"team_id": TOR, "abbrev": "TOR", "name": "Toronto Maple Leafs"},
]


def game(game_id: int, day: str, **overrides: Any) -> dict[str, Any]:
    """A finished regular-season BOS @ TOR game (4-3 TOR in regulation) for marts.games."""
    row: dict[str, Any] = {
        "game_id": game_id,
        "season": 20262027,
        "game_type": "regular",
        "game_date": day,
        "home_team_id": TOR,
        "away_team_id": BOS,
        "home_score": 4,
        "away_score": 3,
        "outcome": "REG",
        "venue": "Scotiabank Arena",
    }
    return row | overrides


def scheduled(game_id: int, day: str, **overrides: Any) -> dict[str, Any]:
    """A BOS @ TOR marts.schedule row starting at 00:00 UTC the next day (19:00 New York)."""
    row: dict[str, Any] = {
        "game_id": game_id,
        "season": 20262027,
        "game_type": "regular",
        "game_date": day,
        "start_time_utc": f"{day}T23:00:00Z",
        "home_team_id": TOR,
        "away_team_id": BOS,
        "venue": "Scotiabank Arena",
        "game_state": "FUT",
    }
    return row | overrides


def player(player_id: int, first: str, last: str, **overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "player_id": player_id,
        "first_name": first,
        "last_name": last,
        "full_name": f"{first} {last}",
        "position": "C",
        "shoots_catches": "L",
        "birth_date": "2000-01-01",
        "birth_country": "CAN",
        "headshot_url": None,
    }
    return row | overrides


def skater_line(game_id: int, player_id: int, team_id: int, **overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "game_id": game_id,
        "player_id": player_id,
        "team_id": team_id,
        "position": "C",
        "goals": 0,
        "assists": 0,
        "points": 0,
        "shots": 1,
        "toi_seconds": 1085,
        "plus_minus": 0,
        "hits": 0,
        "blocked_shots": 0,
        "pim": 0,
        "pp_goals": 0,
        "faceoffs_won": 0,
        "faceoffs_taken": 0,
        "faceoff_win_pct": None,
        "shifts": 20,
        "giveaways": 0,
        "takeaways": 0,
    }
    return row | overrides


def goalie_line(game_id: int, player_id: int, team_id: int, **overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "game_id": game_id,
        "player_id": player_id,
        "team_id": team_id,
        "saves": 27,
        "shots_against": 30,
        "goals_against": 3,
        "save_pct": 0.9,
        "toi_seconds": 3600,
        "starter": True,
        "decision": "W",
    }
    return row | overrides


def shot(
    game_id: int, event_id: int, shooter_id: int, team_id: int, **overrides: Any
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "game_id": game_id,
        "event_id": event_id,
        "period": 1,
        "period_type": "REG",
        "time_in_period": "05:00",
        "shooter_id": shooter_id,
        "team_id": team_id,
        "goalie_id": None,
        "shot_result": "on_net",
        "is_goal": False,
        "shot_type": "wrist",
        "x": 70,
        "y": 5,
        "x_norm": 70,
        "y_norm": 5,
        "strength": "5v5",
        "empty_net": False,
    }
    return row | overrides
