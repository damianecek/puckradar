from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path

from api import stats
from api.db import Conn, current_season, get_conn
from api.lines import PLAYER_COLS, player_ref
from api.models import (
    CountryDetail,
    CountryNightRow,
    GoalieLogRow,
    GoalieSeasonRow,
    PlayerRef,
    SkaterLogRow,
    SkaterSeasonRow,
    TeamRef,
)

router = APIRouter()
ConnDep = Annotated[Conn, Depends(get_conn)]


def _teams(conn: Conn) -> dict[int, TeamRef]:
    return {r["team_id"]: TeamRef(**r) for r in conn.execute("select * from marts.teams")}


def _country_players(conn: Conn, code: str, season: int | None) -> dict[int, dict[str, Any]]:
    """Players born in `code` who played in `season`, with the team of their latest game."""
    rows = conn.execute(
        "select distinct on (pl.player_id) "
        + PLAYER_COLS
        + """, x.team_id
        from (
            select player_id, team_id, game_id from marts.skater_game_stats
            union all
            select player_id, team_id, game_id from marts.goalie_game_stats
        ) as x
        join marts.games as g using (game_id)
        join marts.players as pl using (player_id)
        where pl.birth_country = %(c)s and g.season = %(season)s
        order by pl.player_id, g.game_date desc, g.game_id desc
        """,
        {"c": code, "season": season},
    )
    return {r["p_id"]: r for r in rows}


def _night_row(
    log: SkaterLogRow | GoalieLogRow, team: TeamRef, player: PlayerRef
) -> CountryNightRow:
    return CountryNightRow(
        player=player,
        team=team,
        opponent=log.game.opponent,
        game_id=log.game.game_id,
        is_home=log.game.is_home,
        team_score=log.game.team_score,
        opponent_score=log.game.opponent_score,
        outcome=log.game.outcome,
        skater=log.line if isinstance(log, SkaterLogRow) else None,
        goalie=log.line if isinstance(log, GoalieLogRow) else None,
    )


@router.get("/countries/{code}")
def country(
    conn: ConnDep,
    code: Annotated[str, Path(pattern=r"^[A-Z]{3}$")],
    season: int | None = None,
) -> CountryDetail:
    """Players born in `code`: their lines on the league's last game day, and season tables."""
    season = season or current_season(conn)
    last = conn.execute("select max(game_date) as d from marts.games").fetchone()
    last_date = None if last is None else last["d"]
    teams = _teams(conn)
    players = _country_players(conn, code, season)

    night_where = "pl.birth_country = %(c)s and g.game_date = %(d)s"
    night_params = {"c": code, "d": last_date}
    night: list[SkaterLogRow | GoalieLogRow] = [
        *stats.skater_log(conn, night_where, night_params),
        *stats.goalie_log(conn, night_where, night_params),
    ]
    last_night = [_night_row(r, teams[r.line.team_id], r.line.player) for r in night]

    where = "pl.birth_country = %(c)s and g.season = %(season)s"
    params = {"c": code, "season": season}
    skater_totals = stats.skater_totals(conn, where, params)
    goalie_totals = stats.goalie_totals(conn, where, params)

    def skaters(game_type: str) -> list[SkaterSeasonRow]:
        rows = [
            SkaterSeasonRow(
                player=player_ref(players[pid]), team=teams[players[pid]["team_id"]], totals=t
            )
            for pid, ts in skater_totals.items()
            for t in ts
            if t.game_type == game_type
        ]
        return sorted(rows, key=lambda r: (-r.totals.points, -r.totals.goals, r.player.name))

    def goalies(game_type: str) -> list[GoalieSeasonRow]:
        rows = [
            GoalieSeasonRow(
                player=player_ref(players[pid]), team=teams[players[pid]["team_id"]], totals=t
            )
            for pid, ts in goalie_totals.items()
            for t in ts
            if t.game_type == game_type
        ]
        return sorted(rows, key=lambda r: (-r.totals.games, r.player.name))

    return CountryDetail(
        code=code,
        season=season,
        last_game_date=last_date,
        last_night=last_night,
        skaters=skaters("regular"),
        goalies=goalies("regular"),
        playoff_skaters=skaters("playoff"),
        playoff_goalies=goalies("playoff"),
    )
