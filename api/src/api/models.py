"""Response models. Field names are the API contract the web app's types are generated from."""

import datetime as dt
from typing import Literal

from pydantic import BaseModel, computed_field


class TeamRef(BaseModel):
    team_id: int
    abbrev: str
    name: str

    @computed_field  # type: ignore[prop-decorator]
    @property
    def logo_url(self) -> str:
        return f"https://assets.nhle.com/logos/nhl/svg/{self.abbrev}_light.svg"


class GameSummary(BaseModel):
    game_id: int
    game_date: dt.date
    start_time_utc: dt.datetime | None
    game_type: Literal["regular", "playoff"]
    state: Literal["scheduled", "final"]
    home: TeamRef
    away: TeamRef
    home_score: int | None
    away_score: int | None
    outcome: Literal["REG", "OT", "SO"] | None
    venue: str | None


class GameDay(BaseModel):
    date: dt.date
    games: list[GameSummary]


class GamesOnDate(BaseModel):
    date: dt.date
    prev_date: dt.date | None
    next_date: dt.date | None
    games: list[GameSummary]
