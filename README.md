PuckRadar, len to podstatne o hokeji, PREHLADNE!

## Spustenie lokálne / Running locally

```bash
cp .env.example .env               # then set a password
docker compose up -d --build       # Postgres, API (localhost:8000), web (localhost:3000)
docker compose run --rm ingest     # daily run: yesterday's games, the schedule, new players
```

Then build the marts with dbt (`transform/`, see `CLAUDE.md`). Each part can also run on its own
outside Docker: see `ingest/README.md`, `api/README.md` and `web/README.md`.
