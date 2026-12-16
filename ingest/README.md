# ingest

Pulls NHL API data into `raw.api_responses` (local Postgres from `docker-compose.yml`).

```bash
set -a; . ../.env; set +a                  # DB credentials
uv run python -m ingest.games 2026-12-14   # one NHL date; omit it for yesterday (New York time)
```

Stores the day's score response plus play-by-play and boxscore of each finished game. Re-running a
day is safe: it appends new rows, and the newest row per endpoint wins downstream. Exits 1 if any
game failed.

## Daily run

```bash
uv run python -m ingest.daily
```

The routine run, in order: yesterday's finished games, the schedule from today (about a week
of upcoming games, `/v1/schedule/{date}`), then the landing page of any player not stored yet.
A failing step doesn't skip the next ones; exits 1 if any step failed. The schedule alone:
`uv run python -m ingest.schedule [YYYY-MM-DD]`.

## Backfill

```bash
uv run python -m ingest.backfill 2025-10-07 2026-06-30   # inclusive NHL dates
```

Stores every regular-season and playoff game in the range (preseason is skipped), one line per
day. Games already fully stored are not fetched again, so after a crash or a failed game just run
the same command again. Exits 1 if any day or game failed.

Check that a season's regular season is complete (2025 = 2025-26; empty result = complete):

```sql
SELECT 2025020000 + n AS missing_game_id
FROM generate_series(1, 1312) AS n
WHERE NOT EXISTS (
    SELECT 1 FROM raw.api_responses
    WHERE endpoint = '/v1/gamecenter/' || (2025020000 + n) || '/boxscore'
);
```

## Players

```bash
uv run python -m ingest.players
```

Fetches the landing page (bio, birth country) of every player in a stored boxscore that isn't
stored yet. Run it again after new games are ingested.

## Migrations

```bash
uv run python -m ingest.migrate
```

Applies the files in `src/ingest/migrations/` that the database hasn't run yet, in number order,
each in one transaction, and records them in `public.schema_migrations`. To change the schema, add
`NNN_description.sql` with the next number; never edit a file that is already merged. Docker
Compose runs this as the `migrate` service before `ingest`.
