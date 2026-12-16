"""Response models. Field names are the API contract the web app's types are generated from."""

from pydantic import BaseModel, computed_field


class TeamRef(BaseModel):
    team_id: int
    abbrev: str
    name: str

    @computed_field  # type: ignore[prop-decorator]
    @property
    def logo_url(self) -> str:
        return f"https://assets.nhle.com/logos/nhl/svg/{self.abbrev}_light.svg"
