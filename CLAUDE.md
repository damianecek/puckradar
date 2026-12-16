# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

PuckRadar is a hockey analytics platform (NHL first). It is in a very early stage: most structure and
conventions are not decided yet, so treat what exists as a starting point, not a pattern to copy.
The plan lives in `roadmapa.md` at the repo root (gitignored, local only).

## Current state

- `ingest/`: a Python 3.13 package managed with uv. It pulls data from the NHL API.
  `ingest.games` stores one NHL date's finished games (score, play-by-play, boxscore) as rows in
  `raw.api_responses`, which is append-only (newest row per endpoint wins downstream).
  `ingest.backfill START END` does the same for a date range and skips games already stored.
  Preseason games are never stored. Each game's rows are committed in one transaction.
- `ingest.players` stores each player's landing page (bio, birth country).
- `transform/`: dbt project (own uv project). Staging views dedupe raw (newest row per endpoint, NHL
  game types 2/3 only); marts tables in schema `marts`. Run `uv run dbt build --profiles-dir .`
  from `transform/` with `.env` loaded. CI only runs `dbt parse`.
- `api/`: FastAPI service (own uv project), read-only over `marts`. Run
  `uv run uvicorn api.main:app --reload` from `api/` with `.env` loaded. Tests need Postgres:
  they use the database `POSTGRES_TEST_DB` (default `puckradar_test`, created if missing) and
  recreate its `marts` schema from `api/tests/schema.sql`, which must mirror the real marts.
- `web/`: Next.js (App Router, TypeScript) site in Slovak (`/sk`) and English (`/en`), rendered on
  the server from the API (`API_URL`, default `http://localhost:8000`). Classic ISR via per-page
  `revalidate`; `cacheComponents` is deliberately off (bad URLs must 404/308 before streaming).
  Slovak URL segments are rewrites in `next.config.ts`. API types come from `api/openapi.json`
  (`npm run gen:api`). This Next version differs from older ones: read
  `web/node_modules/next/dist/docs/` before using an API. Node 24 is in `~/.local/node/bin`.
  Checks from `web/`: `npm run lint && npm run typecheck && npm test && npm run build`.
- Schema migrations: numbered SQL files in `ingest/src/ingest/migrations/` (`NNN_name.sql`),
  applied by `python -m ingest.migrate` and recorded in `public.schema_migrations`. Never edit a
  merged file; add a new one. dbt owns the `marts` schema, not migrations.
- `docker-compose.yml`: Postgres (`db`), `migrate` (runs the migrations on `up`, then exits),
  `api` (localhost:8000) and `web` (localhost:3000), all built from their folders' Dockerfiles;
  `ingest` is under the `jobs` profile, run on demand with `docker compose run --rm ingest`
  (the daily run; it runs `migrate` first).
- Credentials come from `.env` (copy it from `.env.example`).

## Commands

Run from `ingest/` (same in `api/`, with `.env` loaded for its tests):

```bash
uv sync
uv run ruff check .
uv run ruff format .
uv run mypy            # strict
uv run pytest          # single test: uv run pytest tests/test_x.py::test_name
                       # ingest's migration tests need Postgres (.env loaded), skipped otherwise
```

CI runs the same checks on every PR. pre-commit runs ruff and mypy.

Keep this file updated as the project takes shape.
