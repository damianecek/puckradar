"""PuckRadar API: read-only JSON over the marts schema."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api import db
from api.routes import countries, games, players, sitemap, teams


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    db.open_pool()
    yield
    db.close_pool()


app = FastAPI(title="PuckRadar API", lifespan=lifespan)
app.include_router(teams.router)
app.include_router(games.router)
app.include_router(players.router)
app.include_router(countries.router)
app.include_router(sitemap.router)
