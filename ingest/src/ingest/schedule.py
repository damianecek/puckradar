"""Store the NHL schedule (about one week of games from a date) for upcoming-game pages."""

import argparse
import sys
from datetime import UTC, date, datetime
from functools import partial
from zoneinfo import ZoneInfo

import httpx

from ingest import raw
from ingest.games import BASE_URL, Fetch, Save, make_fetch


def today_ny(now: datetime) -> date:
    """Today on the NHL's calendar (New York time). `now` must be timezone-aware."""
    return now.astimezone(ZoneInfo("America/New_York")).date()


def run_schedule(day: date, fetch: Fetch, save: Save) -> int:
    """Store the schedule week starting at `day`; return its number of games.

    httpx.HTTPError propagates: there is nothing to store without the response.
    """
    endpoint = f"/v1/schedule/{day.isoformat()}"
    response = fetch(endpoint)
    save([(endpoint, response)])
    return sum(len(week["games"]) for week in response.json()["gameWeek"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "date",
        nargs="?",
        type=date.fromisoformat,
        help="NHL date, YYYY-MM-DD (default: today in New York)",
    )
    args = parser.parse_args(argv)
    day: date = args.date or today_ny(datetime.now(UTC))

    with (
        raw.connect() as conn,
        httpx.Client(base_url=BASE_URL, timeout=10, follow_redirects=True) as client,
    ):
        try:
            n = run_schedule(day, make_fetch(client), partial(raw.save_rows, conn))
        except httpx.HTTPError as exc:
            print(f"schedule {day}: failed: {exc!r}")
            return 1
    print(f"schedule {day}: {n} games")
    return 0


if __name__ == "__main__":
    sys.exit(main())
