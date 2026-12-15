"""Store every regular-season and playoff game in an inclusive range of NHL dates.

Resumable: games already fully stored are not fetched again, so re-running the same command
only fills in what is missing.
"""

import argparse
import sys
import time
from collections.abc import Callable
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import partial

import httpx

from ingest import raw
from ingest.games import BASE_URL, Fetch, Save, make_fetch, run_day


@dataclass
class BackfillResult:
    stored: int = 0
    already: int = 0
    skipped: int = 0
    failed_days: list[date] = field(default_factory=list)
    failed_games: list[int] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failed_days and not self.failed_games


def run_backfill(
    start: date,
    end: date,
    fetch: Fetch,
    save: Save,
    already_stored: AbstractSet[int],
    sleep: Callable[[float], None] = time.sleep,
) -> BackfillResult:
    result = BackfillResult()
    day = start
    while day <= end:
        try:
            day_result = run_day(day, fetch, save, already_stored, sleep)
        except (httpx.HTTPError, KeyError, TypeError) as exc:
            # HTTP failure, or a score response without the expected shape: fail this day only
            print(f"{day}: failed: {exc!r}")
            result.failed_days.append(day)
        else:
            print(f"{day}: {day_result.line()}")
            result.stored += day_result.stored
            result.already += day_result.already
            result.skipped += day_result.skipped
            result.failed_games += day_result.failed
        day += timedelta(days=1)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Store all NHL games between two dates.")
    parser.add_argument("start", type=date.fromisoformat, help="first NHL date, YYYY-MM-DD")
    parser.add_argument("end", type=date.fromisoformat, help="last NHL date (inclusive)")
    args = parser.parse_args(argv)
    if args.end < args.start:
        parser.error("end date is before start date")

    with (
        raw.connect() as conn,
        httpx.Client(base_url=BASE_URL, timeout=10, follow_redirects=True) as client,
    ):
        already = raw.stored_game_ids(conn)
        result = run_backfill(
            args.start, args.end, make_fetch(client), partial(raw.save_rows, conn), already
        )

    print(
        f"total: {result.stored} stored, {result.already} already had, "
        f"{result.skipped} skipped, {len(result.failed_games)} failed"
    )
    if result.failed_days:
        print("failed days: " + ", ".join(str(d) for d in result.failed_days))
    if result.failed_games:
        print("failed games: " + ", ".join(str(g) for g in result.failed_games))
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
