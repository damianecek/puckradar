"""Store one NHL date's finished games (score, play-by-play, boxscore) as raw API responses."""

import argparse
import sys
import time
from collections.abc import Callable
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from functools import partial
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from ingest import raw
from ingest.raw import Row

BASE_URL = "https://api-web.nhle.com"
FINISHED_STATES = {"OFF", "FINAL"}
PRESEASON = 1  # gameType: 1 preseason, 2 regular season, 3 playoffs
PAUSE_SECONDS = 0.5

Fetch = Callable[[str], httpx.Response]  # endpoint path -> response; raises httpx.HTTPError
Save = Callable[[list[Row]], None]  # stores all rows, all or nothing


def split_games(score: dict[str, Any]) -> tuple[list[int], list[tuple[int, str]]]:
    """Return (ids to store, [(id, reason) skipped]) in payload order.

    Preseason games are skipped with reason "preseason"; unfinished ones with their gameState.
    """
    finished: list[int] = []
    skipped: list[tuple[int, str]] = []
    for game in score["games"]:
        if game["gameType"] == PRESEASON:
            skipped.append((game["id"], "preseason"))
        elif game["gameState"] in FINISHED_STATES:
            finished.append(game["id"])
        else:
            skipped.append((game["id"], game["gameState"]))
    return finished, skipped


@dataclass
class DayResult:
    stored: int = 0
    already: int = 0
    skipped: int = 0
    failed: list[int] = field(default_factory=list)

    def line(self) -> str:
        return (
            f"{self.stored} stored, {self.already} already had, "
            f"{self.skipped} skipped, {len(self.failed)} failed"
        )


def run_day(
    day: date,
    fetch: Fetch,
    save: Save,
    already_stored: AbstractSet[int] = frozenset(),
    sleep: Callable[[float], None] = time.sleep,
) -> DayResult:
    """Store the score and every finished game of `day`; each game's two rows in one save.

    Games in `already_stored` are not fetched (the backfill uses this to resume; the daily job
    passes nothing, so re-running a day picks up NHL corrections).
    A failure of the score request itself propagates: without it there is nothing to do.
    """
    endpoint = f"/v1/score/{day.isoformat()}"
    score = fetch(endpoint)
    save([(endpoint, score)])

    result = DayResult()
    finished, skipped = split_games(score.json())
    for game_id, reason in skipped:
        print(f"skip {game_id}: {reason}")
        result.skipped += 1

    for game_id in finished:
        if game_id in already_stored:
            result.already += 1
            continue
        try:
            rows: list[Row] = []
            for kind in ("play-by-play", "boxscore"):
                sleep(PAUSE_SECONDS)
                endpoint = f"/v1/gamecenter/{game_id}/{kind}"
                rows.append((endpoint, fetch(endpoint)))
        except httpx.HTTPError as exc:
            print(f"failed {game_id}: {exc}")
            result.failed.append(game_id)
            continue
        save(rows)
        result.stored += 1
    return result


def make_fetch(client: httpx.Client) -> Fetch:
    """Fetch that raises httpx.HTTPError for bad statuses and for bodies that aren't JSON
    (e.g. a 200 maintenance page), so run_day treats both as one failed game."""

    def fetch(endpoint: str) -> httpx.Response:
        response = client.get(endpoint)
        response.raise_for_status()
        try:
            response.json()
        except ValueError as exc:
            raise httpx.DecodingError(f"not JSON: {exc}", request=response.request) from exc
        return response

    return fetch


def default_day(now: datetime) -> date:
    """Yesterday on the NHL's calendar (New York time). `now` must be timezone-aware."""
    return now.astimezone(ZoneInfo("America/New_York")).date() - timedelta(days=1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Store one NHL date's finished games.")
    parser.add_argument(
        "date",
        nargs="?",
        type=date.fromisoformat,
        help="NHL date, YYYY-MM-DD (default: yesterday in New York)",
    )
    args = parser.parse_args(argv)
    day: date = args.date or default_day(datetime.now(UTC))

    with (
        raw.connect() as conn,
        httpx.Client(base_url=BASE_URL, timeout=10, follow_redirects=True) as client,
    ):
        result = run_day(day, make_fetch(client), partial(raw.save_rows, conn))

    print(f"{day}: {result.line()}")
    return 1 if result.failed else 0


if __name__ == "__main__":
    sys.exit(main())
