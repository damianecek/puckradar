from conftest import BOS, TEAMS, TOR, Seed, game, goalie_line, player, shot, skater_line
from fastapi.testclient import TestClient

PASTA = 11


def seed_skater(seed: Seed) -> None:
    seed("teams", TEAMS)
    seed(
        "games",
        [
            game(1, "2026-12-10"),
            game(2, "2026-12-12"),
            game(3, "2027-04-20", game_type="playoff"),
            game(4, "2025-12-12", season=20252026),
        ],
    )
    seed("players", [player(PASTA, "David", "Pastrnak", position="R", birth_country="CZE")])
    seed(
        "skater_game_stats",
        [
            skater_line(1, PASTA, BOS, goals=2, points=2, toi_seconds=1000),
            skater_line(2, PASTA, BOS, assists=1, points=1, toi_seconds=1002),
            skater_line(3, PASTA, BOS, goals=1, points=1, toi_seconds=1200),
            skater_line(4, PASTA, BOS, goals=3, points=3),
        ],
    )


def test_skater_totals_regular_and_playoff_split(client: TestClient, seed: Seed) -> None:
    seed_skater(seed)

    body = client.get(f"/players/{PASTA}").json()

    assert body["season"] == 20262027
    assert body["player"]["name"] == "David Pastrnak"
    regular, playoff = body["skater_totals"]
    assert (regular["game_type"], regular["games"], regular["goals"], regular["points"]) == (
        "regular",
        2,
        2,
        3,
    )
    assert regular["avg_toi_seconds"] == 1001
    assert (playoff["game_type"], playoff["games"]) == ("playoff", 1)
    assert body["goalie_totals"] == []
    log = body["skater_log"]
    assert [r["game"]["game_id"] for r in log] == [3, 2, 1]
    assert log[1]["game"]["opponent"]["abbrev"] == "TOR"
    assert (log[1]["game"]["is_home"], log[1]["game"]["team_score"]) == (False, 3)


def test_no_playoff_entry_without_playoff_games(client: TestClient, seed: Seed) -> None:
    seed_skater(seed)

    body = client.get(f"/players/{PASTA}", params={"season": 20252026}).json()

    assert [t["game_type"] for t in body["skater_totals"]] == ["regular"]
    assert body["skater_totals"][0]["goals"] == 3


def test_goalie_totals_gaa_and_record(client: TestClient, seed: Seed) -> None:
    seed("teams", TEAMS)
    seed("games", [game(1, "2026-12-10"), game(2, "2026-12-11"), game(3, "2026-12-12")])
    seed("players", [player(15, "Joseph", "Woll", position="G")])
    seed(
        "goalie_game_stats",
        [
            goalie_line(1, 15, TOR, decision="W", goals_against=2, saves=28, shots_against=30),
            goalie_line(2, 15, TOR, decision="L", goals_against=3, saves=27, shots_against=30),
            goalie_line(3, 15, TOR, decision="O", goals_against=1, saves=29, shots_against=30),
        ],
    )

    [totals] = client.get("/players/15").json()["goalie_totals"]

    assert totals["gaa"] == 2.0
    assert (totals["wins"], totals["losses"], totals["ot_losses"]) == (1, 1, 1)
    assert totals["save_pct"] == 0.9333


def test_player_without_games_this_season_is_200_empty(client: TestClient, seed: Seed) -> None:
    seed_skater(seed)
    seed("players", [player(99, "Injured", "Guy")])

    response = client.get("/players/99")

    assert response.status_code == 200
    body = response.json()
    assert body["skater_totals"] == body["goalie_totals"] == []
    assert body["skater_log"] == body["goalie_log"] == []


def test_unknown_player_404(client: TestClient, seed: Seed) -> None:
    assert client.get("/players/123").status_code == 404
    assert client.get("/players/123/shots").status_code == 404


def test_player_shots_filtered_by_season(client: TestClient, seed: Seed) -> None:
    seed_skater(seed)
    seed("shots", [shot(1, 100, PASTA, BOS), shot(4, 100, PASTA, BOS)])

    shots = client.get(f"/players/{PASTA}/shots").json()

    assert [s["game_id"] for s in shots] == [1]


def test_player_without_games_this_season_falls_back_to_latest_season(
    client: TestClient, seed: Seed
) -> None:
    seed_skater(seed)
    seed("players", [player(77, "Retired", "Vet")])
    seed("skater_game_stats", [skater_line(4, 77, BOS, goals=1, points=1)])

    body = client.get("/players/77").json()

    assert body["season"] == 20252026
    assert body["skater_totals"][0]["goals"] == 1
    assert [r["game"]["game_id"] for r in body["skater_log"]] == [4]


def test_explicit_season_is_not_replaced(client: TestClient, seed: Seed) -> None:
    seed_skater(seed)
    seed("players", [player(77, "Retired", "Vet")])
    seed("skater_game_stats", [skater_line(4, 77, BOS)])

    body = client.get("/players/77", params={"season": 20262027}).json()

    assert body["season"] == 20262027
    assert body["skater_totals"] == []
