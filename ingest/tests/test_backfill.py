from datetime import date
from typing import Any

import pytest
from conftest import DAY, FakeApi, no_sleep

from ingest.backfill import main, run_backfill


def test_backfill_covers_every_date_inclusive() -> None:
    api = FakeApi({"games": []})
    result = run_backfill(
        date(2026, 12, 12), date(2026, 12, 14), api.fetch, api.save, set(), sleep=no_sleep
    )
    assert api.fetched == ["/v1/score/2026-12-12", "/v1/score/2026-12-13", "/v1/score/2026-12-14"]
    assert result.ok


def test_backfill_failed_day_does_not_stop_the_run() -> None:
    api = FakeApi({"games": []}, broken={"/v1/score/2026-12-13"})
    result = run_backfill(
        date(2026, 12, 12), date(2026, 12, 14), api.fetch, api.save, set(), sleep=no_sleep
    )
    assert result.failed_days == [date(2026, 12, 13)]
    assert "/v1/score/2026-12-14" in api.fetched
    assert not result.ok


def test_backfill_sums_day_results(score: dict[str, Any]) -> None:
    api = FakeApi(score, broken={"/v1/gamecenter/2026020532/boxscore"})
    result = run_backfill(DAY, DAY, api.fetch, api.save, {2026020535}, sleep=no_sleep)
    assert (result.stored, result.already, result.failed_games) == (3, 1, [2026020532])
    assert not result.ok


def test_backfill_prints_one_line_per_day(capsys: pytest.CaptureFixture[str]) -> None:
    api = FakeApi({"games": []})
    run_backfill(DAY, DAY, api.fetch, api.save, set(), sleep=no_sleep)
    assert "2026-12-14: 0 stored, 0 already had, 0 skipped, 0 failed" in capsys.readouterr().out


def test_backfill_main_rejects_end_before_start() -> None:
    with pytest.raises(SystemExit) as exc:
        main(["2026-12-14", "2026-12-01"])
    assert exc.value.code == 2


def test_backfill_malformed_score_fails_the_day_not_the_run() -> None:
    api = FakeApi({"unexpected": "shape"})  # valid JSON, no "games" key
    result = run_backfill(
        date(2026, 12, 13), date(2026, 12, 14), api.fetch, api.save, set(), sleep=no_sleep
    )
    assert result.failed_days == [date(2026, 12, 13), date(2026, 12, 14)]
    assert not result.ok
