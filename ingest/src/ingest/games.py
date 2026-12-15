"""Store one NHL date's finished games (score, play-by-play, boxscore) as raw API responses."""

from typing import Any

FINISHED_STATES = {"OFF", "FINAL"}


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
