from collections import defaultdict
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from api.db import Conn, get_conn, today_ny
from api.models import GameDay, GamesOnDate, GameSummary
from api.summaries import summaries

router = APIRouter()
ConnDep = Annotated[Conn, Depends(get_conn)]


def by_day(games: list[GameSummary]) -> list[GameDay]:
    days: dict[date, list[GameSummary]] = defaultdict(list)
    for g in games:
        days[g.game_date].append(g)
    return [GameDay(date=d, games=gs) for d, gs in days.items()]


@router.get("/games")
def games_on_date(conn: ConnDep, date: date) -> GamesOnDate:
    """That NHL date's finished games, with the nearest dates that have finished games."""
    games = summaries(conn, "is_final and game_date = %(d)s", {"d": date})
    row = conn.execute(
        """
        select
            (select max(game_date) from marts.games where game_date < %(d)s) as prev_date,
            (select min(game_date) from marts.games where game_date > %(d)s) as next_date
        """,
        {"d": date},
    ).fetchone()
    assert row is not None
    return GamesOnDate(date=date, games=games, **row)


@router.get("/games/recent")
def recent_games(conn: ConnDep, dates: Annotated[int, Query(ge=1, le=31)] = 7) -> list[GameDay]:
    """Finished games of the last `dates` game dates, newest date first."""
    games = summaries(
        conn,
        """is_final and game_date in (
            select distinct game_date from marts.games order by game_date desc limit %(n)s
        )""",
        {"n": dates},
    )
    return list(reversed(by_day(games)))


@router.get("/games/upcoming")
def upcoming_games(
    conn: ConnDep,
    today: Annotated[date, Depends(today_ny)],
    days: Annotated[int, Query(ge=1, le=31)] = 7,
) -> list[GameDay]:
    """Scheduled games from today (New York) for `days` days; already-final ones with scores."""
    games = summaries(
        conn,
        "in_schedule and game_date >= %(start)s and game_date < %(end)s",
        {"start": today, "end": today + timedelta(days=days)},
    )
    return by_day(games)
