from conftest import BOS, TEAMS, TOR, Seed, game, goalie_line, player, skater_line
from fastapi.testclient import TestClient


def seed_country(seed: Seed) -> None:
    seed("teams", TEAMS)
    seed("games", [game(1, "2026-12-10"), game(2, "2026-12-14")])
    seed(
        "players",
        [
            player(21, "Juraj", "Slafkovsky", birth_country="SVK"),
            player(22, "Simon", "Nemec", birth_country="SVK", position="D"),
            player(23, "Jaroslav", "Halak", birth_country="SVK", position="G"),
            player(24, "Auston", "Matthews", birth_country="USA"),
        ],
    )
    seed(
        "skater_game_stats",
        [
            skater_line(2, 21, TOR, goals=1, assists=1, points=2),
            skater_line(1, 21, TOR, goals=1, points=1),
            skater_line(1, 22, BOS, assists=2, points=2),
            skater_line(2, 24, TOR, goals=3, points=3),
        ],
    )
    seed("goalie_game_stats", [goalie_line(1, 23, BOS)])


def test_country_last_night_and_season_tables(client: TestClient, seed: Seed) -> None:
    seed_country(seed)

    body = client.get("/countries/SVK").json()

    assert body["last_game_date"] == "2026-12-14"
    [row] = body["last_night"]
    assert row["player"]["name"] == "Juraj Slafkovsky"
    assert (row["team"]["abbrev"], row["opponent"]["abbrev"]) == ("TOR", "BOS")
    assert (row["team_score"], row["opponent_score"]) == (4, 3)
    assert row["is_home"] is True
    assert row["skater"]["points"] == 2
    assert row["goalie"] is None
    assert [s["player"]["player_id"] for s in body["skaters"]] == [21, 22]
    assert body["skaters"][0]["totals"]["points"] == 3
    assert body["skaters"][1]["team"]["abbrev"] == "BOS"
    [goalie] = body["goalies"]
    assert goalie["player"]["player_id"] == 23
    assert body["playoff_skaters"] == body["playoff_goalies"] == []


def test_country_nobody_last_night(client: TestClient, seed: Seed) -> None:
    seed_country(seed)
    seed("games", [game(3, "2026-12-15")])

    body = client.get("/countries/SVK").json()

    assert body["last_game_date"] == "2026-12-15"
    assert body["last_night"] == []


def test_country_code_validation_422(client: TestClient, seed: Seed) -> None:
    assert client.get("/countries/svk1").status_code == 422
    assert client.get("/countries/svk").status_code == 422


def test_sitemap_entries(client: TestClient, seed: Seed) -> None:
    seed_country(seed)

    body = client.get("/sitemap-entries").json()

    assert body["games"][0] == {
        "game_id": 1,
        "game_date": "2026-12-10",
        "home_abbrev": "TOR",
        "away_abbrev": "BOS",
    }
    assert {"player_id": 22, "name": "Simon Nemec"} in body["players"]
