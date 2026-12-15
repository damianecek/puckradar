"""Store one NHL date's finished games (score, play-by-play, boxscore) as raw API responses."""

import argparse
import sys
import time
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from ingest import raw

BASE_URL = "https://api-web.nhle.com"
FINISHED_STATES = {"OFF", "FINAL"}
PRESEASON = 1  # gameType: 1 preseason, 2 regular season, 3 playoffs
PAUSE_SECONDS = 0.5

Fetch = Callable[[str], httpx.Response]  # endpoint path -> response; raises httpx.HTTPError
Save = Callable[[str, httpx.Response], int]  # (endpoint, response) -> stored row id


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


def run_day(
    day: date, fetch: Fetch, save: Save, sleep: Callable[[float], None] = time.sleep
) -> list[int]:
    """Store the score and every finished game of `day`. Returns ids of games that failed.

    A failure of the score request itself propagates: without it there is nothing to do.
    """
    endpoint = f"/v1/score/{day.isoformat()}"
    score = fetch(endpoint)
    save(endpoint, score)

    finished, skipped = split_games(score.json())
    for game_id, state in skipped:
        print(f"skip {game_id}: {state}")

    failed: list[int] = []
    for game_id in finished:
        try:
            for kind in ("play-by-play", "boxscore"):
                sleep(PAUSE_SECONDS)
                endpoint = f"/v1/gamecenter/{game_id}/{kind}"
                save(endpoint, fetch(endpoint))
        except httpx.HTTPError as exc:
            print(f"failed {game_id}: {exc}")
            failed.append(game_id)
    return failed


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

    with httpx.Client(base_url=BASE_URL, timeout=10, follow_redirects=True) as client:
        failed = run_day(day, make_fetch(client), raw.save)

    print(f"{day}: done, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
