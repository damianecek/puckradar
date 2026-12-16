"""Season aggregates and game logs, per player and game type. `where` filters are written over
the stats table alias `s`, the games alias `g` and the players alias `pl`."""

from typing import Any, LiteralString

from api.db import Conn
from api.lines import PLAYER_COLS, goalie_line, skater_line
from api.models import GoalieLogRow, GoalieTotals, LogGame, SkaterLogRow, SkaterTotals, TeamRef

SKATER_TOTALS = """
    select
        s.player_id, g.game_type,
        count(*)::int as games,
        sum(s.goals)::int as goals,
        sum(s.assists)::int as assists,
        sum(s.points)::int as points,
        sum(s.shots)::int as shots,
        sum(s.plus_minus)::int as plus_minus,
        round(avg(s.toi_seconds))::int as avg_toi_seconds
    from marts.skater_game_stats as s
    join marts.games as g using (game_id)
    join marts.players as pl using (player_id)
"""

GOALIE_TOTALS = """
    select
        s.player_id, g.game_type,
        count(*)::int as games,
        count(*) filter (where s.decision = 'W')::int as wins,
        count(*) filter (where s.decision = 'L')::int as losses,
        count(*) filter (where s.decision = 'O')::int as ot_losses,
        round(sum(s.saves)::numeric / nullif(sum(s.shots_against), 0), 4)::float as save_pct,
        round(sum(s.goals_against) * 3600.0 / nullif(sum(s.toi_seconds), 0), 2)::float as gaa
    from marts.goalie_game_stats as s
    join marts.games as g using (game_id)
    join marts.players as pl using (player_id)
"""

GROUP = " group by s.player_id, g.game_type order by s.player_id, g.game_type desc"


def skater_totals(
    conn: Conn, where: LiteralString, params: dict[str, Any]
) -> dict[int, list[SkaterTotals]]:
    """Per player: regular season first, then playoffs if any."""
    out: dict[int, list[SkaterTotals]] = {}
    for r in conn.execute(SKATER_TOTALS + " where " + where + GROUP, params):
        out.setdefault(r["player_id"], []).append(SkaterTotals(**r))
    return out


def goalie_totals(
    conn: Conn, where: LiteralString, params: dict[str, Any]
) -> dict[int, list[GoalieTotals]]:
    out: dict[int, list[GoalieTotals]] = {}
    for r in conn.execute(GOALIE_TOTALS + " where " + where + GROUP, params):
        out.setdefault(r["player_id"], []).append(GoalieTotals(**r))
    return out


def _log(table: LiteralString) -> LiteralString:
    return (
        "select s.*, "
        + PLAYER_COLS
        + """,
            g.game_date, g.game_type, g.outcome,
            s.team_id = g.home_team_id as is_home,
            case when s.team_id = g.home_team_id then g.home_score else g.away_score end
                as team_score,
            case when s.team_id = g.home_team_id then g.away_score else g.home_score end
                as opponent_score,
            o.team_id as o_team_id, o.abbrev as o_abbrev, o.name as o_name
        from marts."""
        + table
        + """ as s
        join marts.games as g using (game_id)
        join marts.players as pl using (player_id)
        join marts.teams as o
            on o.team_id = case when s.team_id = g.home_team_id
                then g.away_team_id else g.home_team_id end
    """
    )


def log_game(r: dict[str, Any]) -> LogGame:
    return LogGame(
        opponent=TeamRef(team_id=r["o_team_id"], abbrev=r["o_abbrev"], name=r["o_name"]),
        **{k: r[k] for k in LogGame.model_fields if k in r},
    )


ORDER_LOG = " order by g.game_date desc, s.game_id desc"


def skater_log(conn: Conn, where: LiteralString, params: dict[str, Any]) -> list[SkaterLogRow]:
    rows = conn.execute(_log("skater_game_stats") + " where " + where + ORDER_LOG, params)
    return [SkaterLogRow(game=log_game(r), line=skater_line(r)) for r in rows]


def goalie_log(conn: Conn, where: LiteralString, params: dict[str, Any]) -> list[GoalieLogRow]:
    rows = conn.execute(_log("goalie_game_stats") + " where " + where + ORDER_LOG, params)
    return [GoalieLogRow(game=log_game(r), line=goalie_line(r)) for r in rows]
