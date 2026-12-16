# api

Read-only JSON API over the `marts` tables that dbt builds.

```bash
set -a; . ../.env; set +a
uv run uvicorn api.main:app --reload   # http://localhost:8000/docs
```

Tests run against a separate database, `POSTGRES_TEST_DB` (default `puckradar_test`, created if
missing). They recreate its `marts` schema from `tests/schema.sql`, never touching the real one.
When a mart changes, update `tests/schema.sql` to match.
