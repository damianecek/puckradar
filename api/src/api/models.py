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


class PlayerRef(BaseModel):
    player_id: int
    name: str
    position: str | None


class SkaterLine(BaseModel):
    player: PlayerRef
    team_id: int
    goals: int
    assists: int
    points: int
    shots: int
    toi_seconds: int
    plus_minus: int
    hits: int
    blocked_shots: int
    pim: int


class GoalieLine(BaseModel):
    player: PlayerRef
    team_id: int
    shots_against: int
    saves: int
    goals_against: int
    toi_seconds: int
    save_pct: float | None
    decision: str | None


class Shot(BaseModel):
    game_id: int
    event_id: int
    period: int
    period_type: str
    time_in_period: str
    team_id: int
    shooter: PlayerRef
    shot_type: str | None
    shot_result: str
    is_goal: bool
    x_norm: int | None
    y_norm: int | None
    strength: str
    empty_net: bool


class Goal(BaseModel):
    period: int
    period_type: str
    time_in_period: str
    team_id: int
    scorer: PlayerRef
    strength: str
    empty_net: bool


class GameDetail(BaseModel):
    summary: GameSummary
    goals: list[Goal]
    skaters: list[SkaterLine]
    goalies: list[GoalieLine]
    shots: list[Shot]


GameType = Literal["regular", "playoff"]


class PlayerBio(BaseModel):
    player_id: int
    name: str
    first_name: str | None
    last_name: str | None
    position: str | None
    shoots_catches: str | None
    birth_date: dt.date | None
    birth_country: str | None
    headshot_url: str | None


class SkaterTotals(BaseModel):
    game_type: GameType
    games: int
    goals: int
    assists: int
    points: int
    shots: int
    plus_minus: int
    avg_toi_seconds: int


class GoalieTotals(BaseModel):
    game_type: GameType
    games: int
    wins: int
    losses: int
    ot_losses: int
    save_pct: float | None
    gaa: float | None


class LogGame(BaseModel):
    game_id: int
    game_date: dt.date
    game_type: GameType
    is_home: bool
    opponent: TeamRef
    team_score: int
    opponent_score: int
    outcome: Literal["REG", "OT", "SO"] | None


class SkaterLogRow(BaseModel):
    game: LogGame
    line: SkaterLine


class GoalieLogRow(BaseModel):
    game: LogGame
    line: GoalieLine


class PlayerDetail(BaseModel):
    player: PlayerBio
    season: int | None
    skater_totals: list[SkaterTotals]
    goalie_totals: list[GoalieTotals]
    skater_log: list[SkaterLogRow]
    goalie_log: list[GoalieLogRow]


class CountryNightRow(BaseModel):
    player: PlayerRef
    team: TeamRef
    opponent: TeamRef
    game_id: int
    is_home: bool
    team_score: int
    opponent_score: int
    outcome: Literal["REG", "OT", "SO"] | None
    skater: SkaterLine | None
    goalie: GoalieLine | None


class SkaterSeasonRow(BaseModel):
    player: PlayerRef
    team: TeamRef
    totals: SkaterTotals


class GoalieSeasonRow(BaseModel):
    player: PlayerRef
    team: TeamRef
    totals: GoalieTotals


class CountryDetail(BaseModel):
    code: str
    season: int | None
    last_game_date: dt.date | None
    last_night: list[CountryNightRow]
    skaters: list[SkaterSeasonRow]
    goalies: list[GoalieSeasonRow]
    playoff_skaters: list[SkaterSeasonRow]
    playoff_goalies: list[GoalieSeasonRow]


class SitemapGame(BaseModel):
    game_id: int
    game_date: dt.date
    home_abbrev: str
    away_abbrev: str


class SitemapPlayer(BaseModel):
    player_id: int
    name: str


class SitemapEntries(BaseModel):
    games: list[SitemapGame]
    players: list[SitemapPlayer]
