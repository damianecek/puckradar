# ingest

Pulls NHL API data into `raw.api_responses` (local Postgres from `docker-compose.yml`).

```bash
set -a; . ../.env; set +a                  # DB credentials
uv run python -m ingest.games 2026-12-14   # one NHL date; omit it for yesterday (New York time)
```

Stores the day's score response plus play-by-play and boxscore of each finished game. Re-running a
day is safe: it appends new rows, and the newest row per endpoint wins downstream. Exits 1 if any
game failed.
