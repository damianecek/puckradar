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

Marts (NHL regular season and playoffs only; other game types, e.g. the 2026 Olympics, stay in raw):

| Table | One row per |
|---|---|
| `teams` | team (abbrev, name from its latest game) |
| `players` | player seen in a boxscore; bio (birth country…) once `ingest.players` has fetched it |
| `games` | game: season, type, NHL date, teams, final score, outcome (REG/OT/SO) |
| `shots` | shot attempt (no shootouts): result, shooter, goalie, raw and normalized x/y, strength, empty net |
| `skater_game_stats` | skater × game: boxscore line, TOI in seconds, faceoffs counted from play-by-play |
| `goalie_game_stats` | goalie × game |

When you write a test before its model, run with `--no-partial-parse`: otherwise dbt can keep the
test detached from the model it was parsed without.

Example: Slovak players' points on the most recent NHL date:

```sql
SELECT p.first_name, p.last_name, t.abbrev, s.goals, s.assists, s.points
FROM marts.skater_game_stats s
JOIN marts.players p USING (player_id)
JOIN marts.games g USING (game_id)
JOIN marts.teams t ON t.team_id = s.team_id
WHERE p.birth_country = 'SVK'
  AND g.game_date = (SELECT max(game_date) FROM marts.games)
ORDER BY s.points DESC;
```
