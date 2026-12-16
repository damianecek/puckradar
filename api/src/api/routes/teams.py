from typing import Annotated

from fastapi import APIRouter, Depends

from api.db import Conn, get_conn
from api.models import TeamRef

router = APIRouter()


@router.get("/teams")
def teams(conn: Annotated[Conn, Depends(get_conn)]) -> list[TeamRef]:
    rows = conn.execute("select team_id, abbrev, name from marts.teams order by abbrev")
    return [TeamRef(**r) for r in rows]
