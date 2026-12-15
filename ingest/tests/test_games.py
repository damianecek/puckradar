from typing import Any

from ingest.games import split_games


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


def test_split_games_no_games() -> None:
    assert split_games({"games": []}) == ([], [])
