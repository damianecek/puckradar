from datetime import date
from typing import Any

import pytest
from conftest import FakeApi

from ingest import daily, raw
from ingest.games import DayResult
from ingest.players import PlayersResult


def test_daily_runs_all_steps_even_if_games_fail(
    monkeypatch: pytest.MonkeyPatch, score: dict[str, Any]
) -> None:
    api = FakeApi(score)
    calls: list[str] = []

    def run_day(day: date, *args: Any, **kwargs: Any) -> DayResult:
        calls.append(f"games {day}")
        return DayResult(failed=[2026020531])

    def run_schedule(day: date, *args: Any) -> int:
        calls.append(f"schedule {day}")
        return 4

    def run_players(ids: list[int], *args: Any, **kwargs: Any) -> PlayersResult:
        calls.append(f"players {ids}")
        return PlayersResult(stored=len(ids))

    monkeypatch.setattr(daily, "run_day", run_day)
    monkeypatch.setattr(daily, "run_schedule", run_schedule)
    monkeypatch.setattr(daily, "run_players", run_players)
    monkeypatch.setattr(raw, "player_ids_to_fetch", lambda conn: [1, 2])

    code = daily.run_daily(conn=None, fetch=api.fetch, save=api.save, today=date(2026, 12, 16))

    assert calls == ["games 2026-12-15", "schedule 2026-12-16", "players [1, 2]"]
    assert code == 1
