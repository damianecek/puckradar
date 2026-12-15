from datetime import UTC, date, datetime
from typing import Any

import httpx
import pytest

from ingest.games import BASE_URL, default_day, main, make_fetch, run_day, split_games


def test_split_games_all_finished(score: dict[str, Any]) -> None:
    finished, skipped = split_games(score)
    assert finished == [2026020531, 2026020532, 2026020533, 2026020534, 2026020535]
    assert skipped == []


def test_split_games_skips_unfinished(score: dict[str, Any]) -> None:
    score["games"][1]["gameState"] = "LIVE"
    score["games"][3]["gameState"] = "PPD"
    score["games"][4]["gameState"] = "FINAL"
    finished, skipped = split_games(score)
    assert finished == [2026020531, 2026020533, 2026020535]
    assert skipped == [(2026020532, "LIVE"), (2026020534, "PPD")]


def test_split_games_skips_preseason_even_if_finished(score: dict[str, Any]) -> None:
    score["games"][0]["gameType"] = 1  # state stays "OFF"
    score["games"][1]["gameType"] = 3  # playoffs are stored
    finished, skipped = split_games(score)
    assert finished == [2026020532, 2026020533, 2026020534, 2026020535]
    assert skipped == [(2026020531, "preseason")]


def test_split_games_no_games() -> None:
    assert split_games({"games": []}) == ([], [])


class FakeApi:
    """Records calls. Serves `score` for the score endpoint, {} otherwise; raises for `broken`."""

    def __init__(self, score: dict[str, Any], broken: set[str] | None = None) -> None:
        self.score = score
        self.broken = broken or set()
        self.fetched: list[str] = []
        self.saved: list[str] = []

    def fetch(self, endpoint: str) -> httpx.Response:
        self.fetched.append(endpoint)
        if endpoint in self.broken:
            raise httpx.ConnectError("boom")
        body = self.score if endpoint.startswith("/v1/score/") else {}
        return httpx.Response(200, json=body, request=httpx.Request("GET", "https://x" + endpoint))

    def save(self, endpoint: str, response: httpx.Response) -> int:
        self.saved.append(endpoint)
        return len(self.saved)


DAY = date(2026, 12, 14)


def no_sleep(seconds: float) -> None:
    pass


def test_run_day_saves_score_then_both_endpoints_per_game(score: dict[str, Any]) -> None:
    api = FakeApi(score)
    failed = run_day(DAY, api.fetch, api.save, sleep=no_sleep)
    assert failed == []
    assert api.saved[0] == "/v1/score/2026-12-14"
    assert api.saved[1:3] == [
        "/v1/gamecenter/2026020531/play-by-play",
        "/v1/gamecenter/2026020531/boxscore",
    ]
    assert len(api.saved) == 1 + 2 * 5


def test_run_day_skips_unfinished(
    score: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    score["games"][0]["gameState"] = "LIVE"
    api = FakeApi(score)
    run_day(DAY, api.fetch, api.save, sleep=no_sleep)
    assert not any("2026020531" in e for e in api.fetched)
    assert "skip 2026020531: LIVE" in capsys.readouterr().out


def test_run_day_continues_after_failure_and_reports_it(
    score: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    api = FakeApi(score, broken={"/v1/gamecenter/2026020532/boxscore"})
    failed = run_day(DAY, api.fetch, api.save, sleep=no_sleep)
    assert failed == [2026020532]
    assert "/v1/gamecenter/2026020532/play-by-play" in api.saved  # half-stored is fine
    assert "/v1/gamecenter/2026020535/boxscore" in api.saved  # later games still done
    assert "failed 2026020532" in capsys.readouterr().out


def test_run_day_no_games() -> None:
    api = FakeApi({"games": []})
    failed = run_day(DAY, api.fetch, api.save, sleep=no_sleep)
    assert failed == []
    assert api.saved == ["/v1/score/2026-12-14"]


def test_run_day_score_failure_propagates(score: dict[str, Any]) -> None:
    api = FakeApi(score, broken={"/v1/score/2026-12-14"})
    with pytest.raises(httpx.HTTPError):
        run_day(DAY, api.fetch, api.save, sleep=no_sleep)
    assert api.saved == []


def test_run_day_pauses_between_requests(score: dict[str, Any]) -> None:
    pauses: list[float] = []
    api = FakeApi(score)
    run_day(DAY, api.fetch, api.save, sleep=pauses.append)
    assert pauses == [0.5] * (2 * 5)


def test_default_day_uses_new_york_calendar() -> None:
    # 03:00 in Bratislava on Dec 15 is 21:00 Dec 14 in New York, so "yesterday" is Dec 13
    assert default_day(datetime(2026, 12, 15, 2, 0, tzinfo=UTC)) == date(2026, 12, 13)
    assert default_day(datetime(2026, 12, 15, 12, 0, tzinfo=UTC)) == date(2026, 12, 14)


def test_main_rejects_bad_date() -> None:
    with pytest.raises(SystemExit) as exc:
        main(["2026-13-40"])
    assert exc.value.code == 2


def test_fetch_turns_non_json_into_http_error() -> None:
    def html_page(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>maintenance</html>")

    client = httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(html_page))
    with client, pytest.raises(httpx.HTTPError):
        make_fetch(client)("/v1/gamecenter/2026020531/boxscore")
