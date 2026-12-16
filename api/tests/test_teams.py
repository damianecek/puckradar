from conftest import Seed
from fastapi.testclient import TestClient


def test_teams_sorted_with_logo(client: TestClient, seed: Seed) -> None:
    seed(
        "teams",
        [
            {"team_id": 10, "abbrev": "TOR", "name": "Toronto Maple Leafs"},
            {"team_id": 6, "abbrev": "BOS", "name": "Boston Bruins"},
        ],
    )

    teams = client.get("/teams").json()

    assert [t["abbrev"] for t in teams] == ["BOS", "TOR"]
    assert teams[0] == {
        "team_id": 6,
        "abbrev": "BOS",
        "name": "Boston Bruins",
        "logo_url": "https://assets.nhle.com/logos/nhl/svg/BOS_light.svg",
    }
