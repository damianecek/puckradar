import json
from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def score() -> dict[str, Any]:
    """Real /v1/score/2026-12-14 response: 5 games, ids 2026020531-35, all OFF."""
    data: dict[str, Any] = json.loads((FIXTURES / "score_2026-12-14.json").read_text())
    return data


@pytest.fixture
def schedule() -> dict[str, Any]:
    """Trimmed real /v1/schedule/2026-12-16 response: 2 days x 2 games."""
    data: dict[str, Any] = json.loads((FIXTURES / "schedule_2026-12-16.json").read_text())
    return data


DAY = date(2026, 12, 14)


def no_sleep(seconds: float) -> None:
    pass


class FakeApi:
    """Records calls. Serves `score` for score endpoints, {} otherwise; raises for `broken`."""

    def __init__(
        self,
        score: dict[str, Any],
        broken: set[str] | None = None,
        schedule: dict[str, Any] | None = None,
    ) -> None:
        self.score = score
        self.schedule = schedule or {}
        self.broken = broken or set()
        self.fetched: list[str] = []
        self.batches: list[list[str]] = []

    def fetch(self, endpoint: str) -> httpx.Response:
        self.fetched.append(endpoint)
        if endpoint in self.broken:
            raise httpx.ConnectError("boom")
        if endpoint.startswith("/v1/score/"):
            body = self.score
        elif endpoint.startswith("/v1/schedule/"):
            body = self.schedule
        else:
            body = {}
        return httpx.Response(200, json=body, request=httpx.Request("GET", "https://x" + endpoint))

    def save(self, rows: list[tuple[str, httpx.Response]]) -> None:
        self.batches.append([endpoint for endpoint, _ in rows])

    @property
    def saved(self) -> list[str]:
        return [endpoint for batch in self.batches for endpoint in batch]
