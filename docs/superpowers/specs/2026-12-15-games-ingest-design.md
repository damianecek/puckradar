# Games ingest (one day) — design

## Why

PuckRadar's later features (predictions for upcoming games, team and player form, shot map, xG,
"Slovaks last night") all need per-game history. This job stores one NHL date's finished games as
raw API responses. A season backfill (next step) will call it once per date.

## Goals

- `uv run python -m ingest.games [YYYY-MM-DD]` stores every finished game of that NHL date.
- Default date: yesterday in `America/New_York` (the NHL's calendar).
- For each finished game, store both play-by-play (events with coordinates, for the shot map/xG)
  and boxscore (player stat lines, for form/predictions).

## Non-goals (not today)

Backfill, Pydantic validation, schema migrations, retries.

## Anti-goals

- Storing half a game (live/postponed/cancelled games).
- A single failed request silently losing a game: failures must make the job exit non-zero.

## Behaviour

1. GET `/v1/score/{date}`, save the response.
2. For each game in it:
   - not finished (`gameState` not in `OFF`, `FINAL`) → print id + state, skip;
   - finished → GET `/v1/gamecenter/{id}/play-by-play` and `/v1/gamecenter/{id}/boxscore`, save
     each as its own row.
3. One shared `httpx.Client` for the run; ~0.5 s pause between requests.
4. A failing game does not stop the others. At the end, list failed game ids and exit 1.
   Re-running a day is safe (see below).

## Data rules

- `raw.api_responses` is append-only; its schema does not change. Re-runs create duplicate rows;
  downstream (dbt, M2) takes the newest `fetched_at` per endpoint.
- The game id lives in the `endpoint` string (`/v1/gamecenter/{id}/...`); no new column.

## Approaches considered (for re-runs)

- **Append, dedupe downstream (chosen):** raw stays a faithful log, NHL stat corrections stay
  visible, no schema change.
- Unique key + upsert: no duplicates, but needs a schema change (only possible today by wiping the
  volume) and loses history.
- Skip already-stored games: fewer requests, but misses later NHL corrections.

## Tests

No network. Saved real responses in `tests/fixtures/`. Cover: correct game ids found, unfinished
games skipped, one failing game doesn't stop the rest and causes a non-zero exit. Replace the
placeholder "Hello from ingest" test.

## Left to the builder

Module layout inside `ingest/`, how fetching/saving is injected for tests, whether `standings.py`
shares the fetch/save code.
