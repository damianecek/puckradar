from typing import Annotated

from fastapi import APIRouter, Depends

from api.db import Conn, get_conn
from api.models import SitemapEntries, SitemapGame, SitemapPlayer

router = APIRouter()


@router.get("/sitemap-entries")
def sitemap_entries(conn: Annotated[Conn, Depends(get_conn)]) -> SitemapEntries:
    """Everything the web sitemap links to: every finished game and every player."""
    games = conn.execute(
        """
        select g.game_id, g.game_date, h.abbrev as home_abbrev, a.abbrev as away_abbrev
        from marts.games as g
        join marts.teams as h on h.team_id = g.home_team_id
        join marts.teams as a on a.team_id = g.away_team_id
        order by g.game_date, g.game_id
        """
    )
    players = conn.execute(
        "select player_id, full_name as name from marts.players order by player_id"
    )
    return SitemapEntries(
        games=[SitemapGame(**r) for r in games], players=[SitemapPlayer(**r) for r in players]
    )
