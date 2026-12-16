from conftest import BOS, TEAMS, TOR, Seed, game, goalie_line, player, scheduled, shot, skater_line
from fastapi.testclient import TestClient


def seed_final_game(seed: Seed) -> None:
    seed("teams", TEAMS)
    seed("games", [game(1, "2026-12-14")])
    seed(
        "players",
        [
            player(11, "David", "Pastrnak"),
            player(12, "Auston", "Matthews"),
            player(13, "Mitch", "Marner"),
            player(14, "Jeremy", "Swayman", position="G"),
            player(15, "Joseph", "Woll", position="G"),
        ],
    )
    seed(
        "skater_game_stats",
        [
            skater_line(1, 11, BOS, goals=1, points=1),
            skater_line(1, 12, TOR, goals=0, assists=1, points=1),
            skater_line(1, 13, TOR, goals=0, points=0),
        ],
    )
    seed(
        "goalie_game_stats",
        [goalie_line(1, 14, BOS, decision="L"), goalie_line(1, 15, TOR, save_pct=0.9152)],
    )
    seed(
        "shots",
        [
            shot(
                1,
                100,
                11,
                BOS,
                period=2,
                time_in_period="03:10",
                is_goal=True,
                shot_result="goal",
                strength="PP",
            ),
            shot(1, 101, 12, TOR),
            shot(1, 102, 13, TOR, shot_result="missed"),
        ],
    )


def test_final_game_detail(client: TestClient, seed: Seed) -> None:
    seed_final_game(seed)

    body = client.get("/games/1").json()

    assert body["summary"]["state"] == "final"
    [goal] = body["goals"]
    assert goal["scorer"] == {"player_id": 11, "name": "David Pastrnak", "position": "C"}
    assert (goal["period"], goal["time_in_period"], goal["strength"]) == (2, "03:10", "PP")
    assert len(body["shots"]) == 3
    assert body["shots"][0]["shooter"]["name"] == "David Pastrnak"
    tor_skaters = [s for s in body["skaters"] if s["team_id"] == TOR]
    assert [s["player"]["player_id"] for s in tor_skaters] == [12, 13]
    woll = next(g for g in body["goalies"] if g["player"]["player_id"] == 15)
    assert woll["save_pct"] == 0.9152


def test_scheduled_game_detail_has_empty_lists(client: TestClient, seed: Seed) -> None:
    seed("teams", TEAMS)
    seed("schedule", [scheduled(2, "2026-12-17")])

    body = client.get("/games/2").json()

    assert body["summary"]["state"] == "scheduled"
    assert body["goals"] == body["skaters"] == body["goalies"] == body["shots"] == []


def test_unknown_game_404(client: TestClient, seed: Seed) -> None:
    assert client.get("/games/999").status_code == 404


def test_non_numeric_game_id_422(client: TestClient, seed: Seed) -> None:
    assert client.get("/games/abc").status_code == 422
