# transform

dbt project that turns `raw.api_responses` into clean tables.

```bash
set -a; . ../.env; set +a     # DB credentials
uv sync
uv run dbt deps --profiles-dir .
uv run dbt build --profiles-dir .   # builds every model and runs every test
```

- `staging` schema (views): newest raw row per game / player, and one row per play-by-play event.
- `marts` schema (tables): what the website and models read.
