from datetime import date
from typing import Any

import httpx
import pytest
from conftest import FakeApi

from ingest.schedule import run_schedule

TODAY = date(2026, 12, 16)


def test_run_schedule_saves_one_row_and_counts_games(
    score: dict[str, Any], schedule: dict[str, Any]
) -> None:
    api = FakeApi(score, schedule=schedule)

    n = run_schedule(TODAY, api.fetch, api.save)

    assert api.fetched == ["/v1/schedule/2026-12-16"]
    assert api.batches == [["/v1/schedule/2026-12-16"]]
    assert n == 4


def test_run_schedule_propagates_http_error(score: dict[str, Any]) -> None:
    api = FakeApi(score, broken={"/v1/schedule/2026-12-16"})

    with pytest.raises(httpx.HTTPError):
        run_schedule(TODAY, api.fetch, api.save)

    assert api.batches == []
