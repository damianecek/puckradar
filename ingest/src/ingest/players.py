"""Store the landing page (bio, incl. birth country) of every player seen in a stored boxscore.

Resumable: players whose landing page is already stored are not fetched again.
"""

import argparse
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial

import httpx

from ingest import raw
from ingest.games import BASE_URL, PAUSE_SECONDS, Fetch, Save, make_fetch

PROGRESS_EVERY = 100


@dataclass
class PlayersResult:
    stored: int = 0
    failed: list[int] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failed


def run_players(
    ids: list[int], fetch: Fetch, save: Save, sleep: Callable[[float], None] = time.sleep
) -> PlayersResult:
    result = PlayersResult()
    for n, player_id in enumerate(ids, start=1):
        sleep(PAUSE_SECONDS)
        endpoint = f"/v1/player/{player_id}/landing"
        try:
            response = fetch(endpoint)
        except httpx.HTTPError as exc:
            print(f"failed {player_id}: {exc!r}")
            result.failed.append(player_id)
        else:
            save([(endpoint, response)])
            result.stored += 1
        if n % PROGRESS_EVERY == 0:
            print(f"{n}/{len(ids)} players")
    return result


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    with (
        raw.connect() as conn,
        httpx.Client(base_url=BASE_URL, timeout=10, follow_redirects=True) as client,
    ):
        ids = raw.player_ids_to_fetch(conn)
        print(f"{len(ids)} players to fetch")
        result = run_players(ids, make_fetch(client), partial(raw.save_rows, conn))

    print(f"total: {result.stored} stored, {len(result.failed)} failed")
    if result.failed:
        print("failed players: " + ", ".join(str(p) for p in result.failed))
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
