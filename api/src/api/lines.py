"""Per-game player rows (skater and goalie lines, shots) shared by game, player and country
endpoints. Each query selects the player's ref columns as p_id, p_name, p_position."""

from typing import Any, LiteralString

from api.db import Conn
from api.models import GoalieLine, PlayerRef, Shot, SkaterLine

PLAYER_COLS = """
    pl.player_id as p_id,
    coalesce(pl.full_name, '#' || pl.player_id) as p_name,
    pl.position as p_position
"""

SKATER_LINES = (
    "select s.*, "
    + PLAYER_COLS
    + """
    from marts.skater_game_stats as s
    join marts.players as pl using (player_id)
"""
)

GOALIE_LINES = (
    "select s.*, "
    + PLAYER_COLS
    + """
    from marts.goalie_game_stats as s
    join marts.players as pl using (player_id)
"""
)

SHOTS = (
    "select s.*, "
    + PLAYER_COLS
    + """
    from marts.shots as s
    join marts.players as pl on pl.player_id = s.shooter_id
"""
)


def player_ref(row: dict[str, Any]) -> PlayerRef:
    return PlayerRef(player_id=row["p_id"], name=row["p_name"], position=row["p_position"])


def skater_line(row: dict[str, Any]) -> SkaterLine:
    return SkaterLine(player=player_ref(row), **_fields(SkaterLine, row))


def goalie_line(row: dict[str, Any]) -> GoalieLine:
    return GoalieLine(player=player_ref(row), **_fields(GoalieLine, row))


def shot(row: dict[str, Any]) -> Shot:
    return Shot(shooter=player_ref(row), **_fields(Shot, row))


def _fields(model: type[Any], row: dict[str, Any]) -> dict[str, Any]:
    return {k: row[k] for k in model.model_fields if k in row}


def query(
    conn: Conn, base: LiteralString, rest: LiteralString, params: dict[str, Any]
) -> list[dict[str, Any]]:
    return conn.execute(base + rest, params).fetchall()
