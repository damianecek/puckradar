"""The routine run: yesterday's finished games, then the schedule, then missing player bios.

A failing step does not skip the later ones; the exit code is 1 if any step failed.
"""

import argparse
import sys
from datetime import UTC, date, datetime, timedelta
from functools import partial
from typing import Any

import httpx

from ingest import raw
from ingest.games import BASE_URL, Fetch, Save, make_fetch, run_day
from ingest.players import run_players
from ingest.schedule import run_schedule, today_ny


def run_daily(conn: Any, fetch: Fetch, save: Save, today: date) -> int:
    failed = False
    yesterday = today - timedelta(days=1)

    try:
        day = run_day(yesterday, fetch, save)
        print(f"games {yesterday}: {day.line()}")
        failed |= bool(day.failed)
    except httpx.HTTPError as exc:
        print(f"games {yesterday}: failed: {exc!r}")
        failed = True

    try:
        n = run_schedule(today, fetch, save)
        print(f"schedule {today}: {n} games")
    except httpx.HTTPError as exc:
        print(f"schedule {today}: failed: {exc!r}")
        failed = True

    players = run_players(raw.player_ids_to_fetch(conn), fetch, save)
    print(f"players: {players.stored} stored, {len(players.failed)} failed")
    failed |= not players.ok

    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    with (
        raw.connect() as conn,
        httpx.Client(base_url=BASE_URL, timeout=10, follow_redirects=True) as client,
    ):
        return run_daily(
            conn, make_fetch(client), partial(raw.save_rows, conn), today_ny(datetime.now(UTC))
        )


if __name__ == "__main__":
    sys.exit(main())
