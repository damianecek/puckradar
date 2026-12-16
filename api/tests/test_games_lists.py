from conftest import TEAMS, Seed, game, scheduled
from fastapi.testclient import TestClient


def test_games_on_date_with_neighbours(client: TestClient, seed: Seed) -> None:
    seed("teams", TEAMS)
    seed("games", [game(1, "2026-12-12"), game(2, "2026-12-14"), game(3, "2026-12-15")])
    seed("schedule", [scheduled(2, "2026-12-14")])

    body = client.get("/games", params={"date": "2026-12-14"}).json()

    assert body["date"] == "2026-12-14"
    assert body["prev_date"] == "2026-12-12"
    assert body["next_date"] == "2026-12-15"
    [g] = body["games"]
    assert g["game_id"] == 2
    assert g["state"] == "final"
    assert (g["away"]["abbrev"], g["away_score"], g["home"]["abbrev"], g["home_score"]) == (
        "BOS",
        3,
        "TOR",
        4,
    )
    assert g["start_time_utc"] == "2026-12-14T23:00:00Z"


def test_games_on_empty_date_is_empty_not_404(client: TestClient, seed: Seed) -> None:
    seed("teams", TEAMS)
    seed("games", [game(1, "2026-12-12")])

    response = client.get("/games", params={"date": "2026-12-13"})

    assert response.status_code == 200
    assert response.json()["games"] == []
    assert response.json()["prev_date"] == "2026-12-12"
    assert response.json()["next_date"] is None


def test_bad_date_is_422(client: TestClient, seed: Seed) -> None:
    assert client.get("/games", params={"date": "2026-13-45"}).status_code == 422


def test_recent_groups_by_date_newest_first(client: TestClient, seed: Seed) -> None:
    seed("teams", TEAMS)
    seed(
        "games",
        [
            game(1, "2026-12-12"),
            game(2, "2026-12-14"),
            game(3, "2026-12-15"),
            game(4, "2026-12-15"),
        ],
    )

    days = client.get("/games/recent", params={"dates": 2}).json()

    assert [d["date"] for d in days] == ["2026-12-15", "2026-12-14"]
    assert [g["game_id"] for g in days[0]["games"]] == [3, 4]


def test_recent_dates_out_of_range_is_422(client: TestClient, seed: Seed) -> None:
    assert client.get("/games/recent", params={"dates": 0}).status_code == 422
    assert client.get("/games/recent", params={"dates": 32}).status_code == 422


def test_upcoming_final_only_when_in_games(client: TestClient, seed: Seed) -> None:
    seed("teams", TEAMS)
    seed("games", [game(1, "2026-12-16")])
    seed(
        "schedule",
        [
            scheduled(1, "2026-12-16", game_state="OFF"),
            scheduled(2, "2026-12-16", game_state="OFF", start_time_utc="2026-12-17T01:00:00Z"),
        ],
    )

    [today] = client.get("/games/upcoming").json()

    a, b = today["games"]
    assert (a["game_id"], a["state"], a["home_score"]) == (1, "final", 4)
    assert (b["game_id"], b["state"], b["home_score"], b["outcome"]) == (2, "scheduled", None, None)


def test_upcoming_window_uses_today_ny(client: TestClient, seed: Seed) -> None:
    seed("teams", TEAMS)
    seed(
        "schedule",
        [
            scheduled(1, "2026-12-15"),
            scheduled(2, "2026-12-16"),
            scheduled(3, "2026-12-22"),
            scheduled(4, "2026-12-23"),
        ],
    )

    days = client.get("/games/upcoming", params={"days": 7}).json()

    assert [d["date"] for d in days] == ["2026-12-16", "2026-12-22"]
