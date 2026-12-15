# Season backfill — design

## Why

M2 (dbt) and later predictions and team/player form need history; today there is one day. Backfill
2025-26 (full, incl. playoffs) and 2026-27 to date (~1,900 games, ~3,800 requests, ~35–40 min).

## Goals

- `uv run python -m ingest.backfill START END` (inclusive NHL dates) stores every regular-season and
  playoff game in the range, reusing the daily job's logic.
- Re-running the same command fetches only what is missing.
- One line of progress per day; a summary and exit code at the end.

## Non-goals

Migrations, Pydantic validation, seasons before 2025-26, automating the completeness check.

## Anti-goals

- A crash late in the run losing everything already fetched.
- A half-stored game (play-by-play without boxscore).
- One bad day or game stopping a 40-minute run.

## Behaviour

Per date:
1. Fetch + save the score response; commit it on its own.
2. For each game: skip if preseason (`gameType` 1), unfinished, or already stored (both its
   play-by-play and boxscore rows exist). Otherwise fetch both, then save both in one transaction.
3. Print `YYYY-MM-DD: N stored, N already had, N skipped, N failed`.
4. A failing game (HTTP error / non-JSON) → recorded, next game. A failing score request → day
   recorded, next day. Postgres errors still crash the run.

End: summary with totals, failed days, failed game ids; exit 1 if anything failed, else 0.

## Shared changes (daily job too)

- Preseason games are skipped (`skip {id}: preseason`); regular (2) and playoffs (3) are stored.
- One Postgres connection per run; `raw` functions take the connection.
- Each game is committed as one transaction.
- The daily job does **not** skip already-stored games: re-running a day re-fetches it, so NHL
  stat corrections still arrive (newest row wins downstream, as before).

## Approaches considered (resuming after a crash)

- **Skip games already stored (chosen):** re-running is the cure for every failure, so it should be
  cheap; game-level so a day with one failed game still retries that game.
- Start over: works (newest row wins) but repeats the whole run and doubles storage.
- Manual `--from DATE`: no DB reads, but relies on the user knowing where it died and misses
  individual failed games.

## Completeness check

README gets a SQL query listing missing regular-season game ids for a season (expected
`{season}020001`–`{season}021312`); empty result = complete.

## Tests

No network or DB. Cover: preseason skipped, already-stored games skipped, a game's two rows saved
together, a failed day doesn't stop the run, exit code.

## Left to the builder

Module layout, how the transaction boundary is passed to the shared code, summary wording.
