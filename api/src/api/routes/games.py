from collections import defaultdict
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from api import lines
from api.db import Conn, get_conn, today_ny
from api.models import GameDay, GameDetail, GamesOnDate, GameSummary, Goal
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


@router.get("/games/{game_id}")
def game_detail(conn: ConnDep, game_id: int) -> GameDetail:
    """One game. A game that hasn't been played yet has its summary and empty lists."""
    found = summaries(conn, "game_id = %(g)s", {"g": game_id})
    if not found:
        raise HTTPException(404, "game not found")
    params = {"g": game_id}
    shots = [
        lines.shot(r)
        for r in lines.query(
            conn, lines.SHOTS, " where s.game_id = %(g)s order by s.event_id", params
        )
    ]
    goals = sorted(
        (s for s in shots if s.is_goal),
        key=lambda s: (s.period, s.time_in_period, s.event_id),
    )
    skaters = lines.query(
        conn,
        lines.SKATER_LINES,
        " where s.game_id = %(g)s order by s.team_id, s.points desc, s.goals desc, s.player_id",
        params,
    )
    goalies = lines.query(
        conn,
        lines.GOALIE_LINES,
        " where s.game_id = %(g)s order by s.team_id, s.toi_seconds desc",
        params,
    )
    return GameDetail(
        summary=found[0],
        goals=[
            Goal(scorer=s.shooter, **s.model_dump(include=set(Goal.model_fields) - {"scorer"}))
            for s in goals
        ],
        skaters=[lines.skater_line(r) for r in skaters],
        goalies=[lines.goalie_line(r) for r in goalies],
        shots=shots,
    )
