"""Store one NHL date's finished games (score, play-by-play, boxscore) as raw API responses."""

import time
from collections.abc import Callable
from datetime import date
from typing import Any

import httpx

FINISHED_STATES = {"OFF", "FINAL"}
PAUSE_SECONDS = 0.5

Fetch = Callable[[str], httpx.Response]  # endpoint path -> response; raises httpx.HTTPError
Save = Callable[[str, httpx.Response], int]  # (endpoint, response) -> stored row id


def split_games(score: dict[str, Any]) -> tuple[list[int], list[tuple[int, str]]]:
    """Return (finished game ids, [(id, gameState) of games not finished]) in payload order."""
    finished: list[int] = []
    skipped: list[tuple[int, str]] = []
    for game in score["games"]:
        if game["gameState"] in FINISHED_STATES:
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
