"""One query shape for game summaries, shared by every endpoint that lists games.

A game is final only when it is in marts.games; a game only in marts.schedule is scheduled,
whatever the schedule's game_state says.
"""

from typing import Any, LiteralString

from api.db import Conn
from api.models import GameSummary, TeamRef

SUMMARIES = """
    select
        game_id,
        coalesce(g.game_date, s.game_date) as game_date,
        s.start_time_utc,
        coalesce(g.game_type, s.game_type) as game_type,
        case when g.game_id is not null then 'final' else 'scheduled' end as state,
        g.game_id is not null as is_final,
        s.game_id is not null as in_schedule,
        h.team_id as home_team_id, h.abbrev as home_abbrev, h.name as home_name,
        a.team_id as away_team_id, a.abbrev as away_abbrev, a.name as away_name,
        g.home_score, g.away_score, g.outcome,
        coalesce(g.venue, s.venue) as venue
    from marts.games as g
    full join marts.schedule as s using (game_id)
    join marts.teams as h on h.team_id = coalesce(g.home_team_id, s.home_team_id)
    join marts.teams as a on a.team_id = coalesce(g.away_team_id, s.away_team_id)
"""


def summary(row: dict[str, Any]) -> GameSummary:
    return GameSummary(
        **{k: row[k] for k in GameSummary.model_fields if k in row},
        home=TeamRef(team_id=row["home_team_id"], abbrev=row["home_abbrev"], name=row["home_name"]),
        away=TeamRef(team_id=row["away_team_id"], abbrev=row["away_abbrev"], name=row["away_name"]),
    )


def summaries(conn: Conn, where: LiteralString, params: dict[str, Any]) -> list[GameSummary]:
    """Summaries matching `where` (a filter over the SUMMARIES columns), oldest first; within a
    day by start time, then game id."""
    query: LiteralString = (
        "select * from ("
        + SUMMARIES
        + ") as x where "
        + where
        + " order by game_date, start_time_utc nulls last, game_id"
    )
    return [summary(r) for r in conn.execute(query, params)]
