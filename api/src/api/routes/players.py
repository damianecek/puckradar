from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from api import lines, stats
from api.db import Conn, current_season, get_conn
from api.models import PlayerBio, PlayerDetail, Shot

router = APIRouter()
ConnDep = Annotated[Conn, Depends(get_conn)]


def _bio(conn: Conn, player_id: int) -> dict[str, Any]:
    row = conn.execute(
        "select *, full_name as name from marts.players where player_id = %s", (player_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, "player not found")
    return row


@router.get("/players/{player_id}")
def player_detail(conn: ConnDep, player_id: int, season: int | None = None) -> PlayerDetail:
    """Bio, season totals (regular, then playoffs if any) and game log, newest first."""
    bio = PlayerBio(**_bio(conn, player_id))
    season = season or current_season(conn)
    where = "s.player_id = %(p)s and g.season = %(season)s"
    params = {"p": player_id, "season": season}
    return PlayerDetail(
        player=bio,
        season=season,
        skater_totals=stats.skater_totals(conn, where, params).get(player_id, []),
        goalie_totals=stats.goalie_totals(conn, where, params).get(player_id, []),
        skater_log=stats.skater_log(conn, where, params),
        goalie_log=stats.goalie_log(conn, where, params),
    )


@router.get("/players/{player_id}/shots")
def player_shots(conn: ConnDep, player_id: int, season: int | None = None) -> list[Shot]:
    _bio(conn, player_id)
    season = season or current_season(conn)
    rows = lines.query(
        conn,
        lines.SHOTS,
        """ join marts.games as g using (game_id)
            where s.shooter_id = %(p)s and g.season = %(season)s
            order by g.game_date, s.event_id""",
        {"p": player_id, "season": season},
    )
    return [lines.shot(r) for r in rows]
