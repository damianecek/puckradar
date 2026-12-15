# M2 Data Models Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Player nationality is ingested, and a dbt project in `transform/` builds `teams`, `players`, `games`, `shots`, `skater_game_stats` and `goalie_game_stats` from `raw.api_responses`, guarded by tests.

**Architecture:** A new `ingest.players` job, built like the backfill (pure `run_players` with injected fetch/save, plus SQL helpers in `raw.py`). A separate uv project `transform/` holds dbt-postgres: four staging views that dedupe raw to the newest row per endpoint, and six mart tables. dbt tests (generic, one singular, unit tests for strength) are the TDD gate for the SQL.

**Tech Stack:** Python 3.13, uv, httpx, psycopg 3, pytest; dbt-core + dbt-postgres (≥ 1.8 for `unit_tests`), dbt_utils; Postgres 17.

**Spec:** `docs/superpowers/specs/2026-12-15-m2-data-models-design.md`

## Global Constraints

- Raw dedupe: newest row per endpoint by `fetched_at DESC, id DESC`. M2 never reads `/v1/score/...` rows.
- Schemas: staging views in `staging`, marts tables in `marts`, named literally (override `generate_schema_name`).
- dbt runs from `transform/`: `uv run dbt <cmd> --profiles-dir .`, with `.env` loaded (`set -a; . ../.env; set +a`). `profiles.yml` uses `env_var('POSTGRES_HOST', 'localhost')`, `env_var('POSTGRES_PORT', '5432')` and the required `POSTGRES_DB`/`USER`/`PASSWORD`.
- `game_type`: 2 → `regular`, 3 → `playoff`. `outcome` ∈ {REG, OT, SO}. `shot_result` ∈ {goal, on_net, missed, blocked}. `strength` ∈ {5v5, 4v4, 3v3, PP, SH, other}.
- Strength order (spec): penalty shot `1010`/`0101` → other; equal 3–5 with both goalies in → `NvN`; unequal, both ≤ 5 → PP/SH; else other. `situationCode` digits: away goalie, away skaters, home skaters, home goalie.
- Normalization: the shooter attacks +x iff (home and `homeTeamDefendingSide='left'`) or (away and `'right'`); otherwise `x_norm = -x`, `y_norm = -y`.
- Shootout (`periodType='SO'`) events never enter `shots`.
- Python checks from `ingest/`: `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`. dbt gate from `transform/`: `uv run dbt build --profiles-dir .` exits 0.
- The backfill may still be running. Every dbt check must pass on partial data, so nothing may assume a complete season.

## Review Focus

1. **A game present in raw twice** (daily job re-run): every mart still has one row per key. Pinned by the `unique` tests in Tasks 3–5. A real duplicate already exists: 2026-12-14 was stored three times.
2. **A boxscore player with no landing row yet** (players job not re-run after new games): they still appear in `players` with null bio columns, and `relationships` tests still pass. Test in Task 3.
3. **Goals with no `goalieInNetId`** (empty net): `goalie_id` is null and `empty_net` is true. Pinned by the unit test row `0651` in Task 4.
4. **A game whose play-by-play exists but boxscore doesn't** (can't happen with per-game transactions, but older rows from the first daily-job version were stored separately): marts use inner joins only where both are required. Stats come from the boxscore alone and games/shots from play-by-play alone, so neither drops the other's rows.
5. **Overtime goals**: they're in `shots` with `period_type='OT'` and count in goals-match-score. Shootout games are excluded from that test only.

---

### Task 1: `ingest.players`: store player landing pages

**Files:**
- Create: `ingest/src/ingest/players.py`, `ingest/tests/test_players.py`
- Modify: `ingest/src/ingest/raw.py`, `ingest/README.md`

**Interfaces:**
- Consumes: `make_fetch`, `BASE_URL`, `Fetch`, `Save`, `PAUSE_SECONDS` from `games`; `connect`, `save_rows` from `raw`; `FakeApi`, `no_sleep` from `tests/conftest.py`.
- Produces:
  - `raw.player_ids_to_fetch(conn) -> list[int]`: sorted ids in any boxscore's `playerByGameStats.{homeTeam,awayTeam}.{forwards,defense,goalies}[*].playerId`, minus ids that already have an endpoint `/v1/player/{id}/landing`.
  - `players.PlayersResult` dataclass: `stored: int = 0`, `failed: list[int]` (empty by default), `ok` property.
  - `players.run_players(ids: list[int], fetch: Fetch, save: Save, sleep: Callable[[float], None] = time.sleep) -> PlayersResult`: for each id, `sleep(PAUSE_SECONDS)`, fetch `/v1/player/{id}/landing`, then `save([row])`. On `httpx.HTTPError`, record the id and continue. Print `{n}/{total} players` every 100 ids.
  - `players.main(argv: list[str] | None = None) -> int`: no arguments; connects, gets the ids, runs, prints `total: N stored, N failed` (plus `failed players: …` when there are any); returns `0 if ok else 1`.

- [ ] **Step 1: Write the failing tests**

```python
def test_run_players_fetches_and_saves_each_landing_separately():
    api = FakeApi({})
    result = run_players([8473512, 8481596], api.fetch, api.save, sleep=no_sleep)
    assert api.batches == [["/v1/player/8473512/landing"], ["/v1/player/8481596/landing"]]
    assert (result.stored, result.failed, result.ok) == (2, [], True)

def test_run_players_failure_does_not_stop_the_run():
    api = FakeApi({}, broken={"/v1/player/1/landing"})
    result = run_players([1, 2], api.fetch, api.save, sleep=no_sleep)
    assert result.failed == [1] and result.stored == 1 and not result.ok

def test_run_players_pauses_before_each_request():
    pauses = []
    run_players([1, 2, 3], FakeApi({}).fetch, FakeApi({}).save, sleep=pauses.append)
    assert pauses == [0.5] * 3
```

- [ ] **Step 2: Run** `uv run pytest tests/test_players.py -v`. Expected: FAIL (ModuleNotFoundError `ingest.players`).
- [ ] **Step 3: Implement** `raw.player_ids_to_fetch` and `players.py`.
- [ ] **Step 4: Run all Python checks.** Expected: all pass.
- [ ] **Step 5: Commit** `[ADD] Player landing ingest`
- [ ] **Step 6: Real run in the background** (env loaded, from `ingest/`): `uv run python -m ingest.players`. Expected: exit 0, and `stored` equals the number of distinct players in the stored boxscores. It can run alongside the backfill. Re-run it after the backfill finishes to pick up the new players.

---

### Task 2: dbt project scaffold + staging

**Files:**
- Create: `transform/pyproject.toml` (uv project, `requires-python = ">=3.13"`, deps `dbt-core>=1.10`, `dbt-postgres>=1.9`), `transform/.python-version`, `transform/dbt_project.yml` (name `puckradar`, profile `puckradar`; `models: puckradar: staging: +materialized: view, +schema: staging; marts: +materialized: table, +schema: marts`), `transform/profiles.yml`, `transform/packages.yml` (`dbt-labs/dbt_utils`), `transform/macros/generate_schema_name.sql` (custom schema used as-is), `transform/models/staging/_sources.yml` (source `raw.api_responses`), `transform/models/staging/stg_play_by_play.sql`, `stg_boxscore.sql`, `stg_player_landing.sql`, `stg_plays.sql`, `transform/models/staging/_staging.yml`, `transform/README.md`
- Modify: `.gitignore` (`transform/target/`, `transform/dbt_packages/`, `transform/logs/`), `.github/workflows/ci.yml` (new job `transform`: setup-uv, `uv sync --locked`, `uv run dbt deps`, `uv run dbt parse --profiles-dir .` with dummy `POSTGRES_DB/USER/PASSWORD` env)

**Interfaces:**
- Produces (columns later tasks rely on):
  - `stg_play_by_play`: `game_id bigint`, `payload jsonb`
  - `stg_boxscore`: `game_id bigint`, `payload jsonb`
  - `stg_player_landing`: `player_id bigint`, `payload jsonb`
  - `stg_plays`: `game_id`, `home_team_id int`, `away_team_id int`, `event_id int`, `type_desc_key text`, `period int`, `period_type text`, `time_in_period text`, `situation_code text`, `home_team_defending_side text`, `details jsonb`

The game and player ids come from the endpoint string with `substring(endpoint from '^/v1/gamecenter/(\d+)/')` and `'^/v1/player/(\d+)/landing$'`, cast to bigint.

- [ ] **Step 1: Write the failing tests** in `_staging.yml`: `unique` + `not_null` on `stg_play_by_play.game_id`, `stg_boxscore.game_id` and `stg_player_landing.player_id`; `dbt_utils.unique_combination_of_columns` on `stg_plays (game_id, event_id)`; `not_null` on `stg_plays.type_desc_key`.
- [ ] **Step 2: Run** `uv sync && uv run dbt deps && uv run dbt build --profiles-dir . --select staging`. Expected: FAIL (the models don't exist yet). The point is to see the tests are wired up.
- [ ] **Step 3: Implement** the four staging models (dedupe with `row_number() over (partition by endpoint order by fetched_at desc, id desc) = 1`).
- [ ] **Step 4: Run** `uv run dbt build --profiles-dir . --select staging`. Expected: PASS. Also confirm the dedupe really ran: `select count(*) from staging.stg_play_by_play where game_id = 2026020531` returns 1, even though raw has 3 rows for that game.
- [ ] **Step 5: Run** `uv run dbt parse --profiles-dir .` with dummy env vars and no database. Expected: exit 0 (this is the CI step).
- [ ] **Step 6: Commit** `[ADD] dbt project and staging models`

---

### Task 3: `teams`, `players`, `games`

**Files:**
- Create: `transform/models/marts/teams.sql`, `players.sql`, `games.sql`, `transform/models/marts/_marts.yml`

**Interfaces:**
- Consumes: the staging models (Task 2).
- Produces the column lists in the spec, exactly as named there. Each team's `abbrev`/`name` comes from its latest game. `players` = all player ids appearing in `stg_boxscore` (forwards, defense, goalies) left-joined to `stg_player_landing` for bio columns.

- [ ] **Step 1: Write the failing tests** in `_marts.yml`:
  - `unique` + `not_null` on `teams.team_id`, `players.player_id`, `games.game_id`
  - `not_null` on `games.season`, `game_date`, `home_team_id`, `away_team_id`, `home_score`, `away_score`
  - `relationships` from `games.home_team_id`/`away_team_id` to `teams.team_id`
  - `accepted_values` on `games.game_type` {regular, playoff} and `games.outcome` {REG, OT, SO}
- [ ] **Step 2: Run** `uv run dbt build --profiles-dir . --select marts`. Expected: FAIL (models missing).
- [ ] **Step 3: Implement** the three models.
- [ ] **Step 4: Run** the same build. Expected: PASS. Spot check: `select abbrev, name from marts.teams where team_id = 9` returns `OTT | Ottawa Senators`. Before Task 1's run, `select count(*) from marts.players where birth_country is null` is > 0 and the build still passes (Review Focus 2).
- [ ] **Step 5: Commit** `[ADD] teams, players, games marts`

---

### Task 4: `shots` with normalization and strength

**Files:**
- Create: `transform/models/marts/shots.sql`, `transform/tests/goals_match_score.sql`, `transform/models/marts/_shots_unit_tests.yml`
- Modify: `transform/models/marts/_marts.yml`

**Interfaces:**
- Consumes: `stg_plays` (Task 2), `games` (Task 3).
- Produces: `shots` with the spec's columns: `game_id, event_id, period, period_type, time_in_period, shooter_id, team_id, goalie_id, shot_result, is_goal, shot_type, x, y, x_norm, y_norm, strength, empty_net`.

Goals-match-score (`tests/goals_match_score.sql`): it returns games where `outcome <> 'SO'` and the count of `is_goal` shots for the home (away) team differs from `home_score` (`away_score`). Teams with 0 goals need care: compute both counts from `games` left-joined to aggregated shots, so a team with no goals compares 0 to 0.

- [ ] **Step 1: Write the failing tests**
  - In `_marts.yml`: `dbt_utils.unique_combination_of_columns` (game_id, event_id); `not_null` on game_id, event_id, shooter_id, team_id, shot_result, strength; `relationships` from shots.game_id → games and shooter_id → players; `accepted_values` for shot_result and strength.
  - `tests/goals_match_score.sql` as described above.
  - Unit test `shots_strength_and_normalization` (`unit_tests:` on model `shots`; mock `ref('stg_plays')` and `ref('games')`). Home team 9, away 7. Each input row → expected `(strength, empty_net, x_norm)`:

    | situation | shooter team | type | x, side | expected |
    |---|---|---|---|---|
    | 1551 | 9 (home) | shot-on-goal | 60, left | 5v5, false, 60 |
    | 1551 | 7 (away) | shot-on-goal | 60, left | 5v5, false, -60 |
    | 1451 | 9 (home) | goal | -70, right | PP, false, 70 |
    | 1451 | 7 (away) | missed-shot | -70, right | SH, false, -70 |
    | 0651 | 9 (home) | goal, no goalieInNetId | 80, left | other, true, 80 |
    | 1010 | 9 (home) | goal | 85, left | other, false, 85 |
    | 1551 | 9 (home) | goal, periodType SO | 85, left | (row absent) |

- [ ] **Step 2: Run** `uv run dbt build --profiles-dir . --select shots+ goals_match_score`. Expected: FAIL (model missing).
- [ ] **Step 3: Implement** `shots.sql`.
- [ ] **Step 4: Run** the same build. Expected: PASS, including `goals_match_score` on all stored games. If it fails, read which games fail and fix the cause (dedupe, the SO filter, the owner team). Never filter the failing games out to make it pass.
- [ ] **Step 5: Sanity query:** `select strength, count(*) from marts.shots group by 1`. Expected: 5v5 is the clear majority, then PP and SH; `other` is small.
- [ ] **Step 6: Commit** `[ADD] shots mart with normalized coordinates and strength`

---

### Task 5: `skater_game_stats`, `goalie_game_stats`, docs

**Files:**
- Create: `transform/models/marts/skater_game_stats.sql`, `goalie_game_stats.sql`
- Modify: `transform/models/marts/_marts.yml`, `transform/README.md`, root `CLAUDE.md` (stays uncommitted, as before)

**Interfaces:**
- Consumes: `stg_boxscore`, `stg_plays`, `players` (Tasks 2–3).
- Produces the spec's columns. `toi_seconds` = `split_part(toi,':',1)::int*60 + split_part(toi,':',2)::int`. `faceoffs_won`/`faceoffs_taken` are counted from `stg_plays` faceoff events (`details.winningPlayerId` / `losingPlayerId`) per (game, player); `faceoff_win_pct` = won/taken, null when taken = 0. `team_id` = the boxscore side (`homeTeam`/`awayTeam`) mapped to the game's team id.

- [ ] **Step 1: Write the failing tests** in `_marts.yml`: `dbt_utils.unique_combination_of_columns` (game_id, player_id) on both tables; `not_null` on game_id, player_id, team_id, toi_seconds; `relationships` to games and players; and a singular test `tests/skater_goals_match_shots.sql` that returns (game, player) pairs where the box-score `goals` differs from the count of `is_goal` shots for that shooter (excluding shootout games).
- [ ] **Step 2: Run** `uv run dbt build --profiles-dir . --select skater_game_stats+ goalie_game_stats+`. Expected: FAIL (models missing).
- [ ] **Step 3: Implement** both models.
- [ ] **Step 4: Run** the full `uv run dbt build --profiles-dir .`. Expected: PASS, everything. Spot check: in game 2026020531, player 8481596 (S. Pinto) has `toi_seconds = 1363` and `shots = 3`. `select count(*) from marts.skater_game_stats where position = 'D' and faceoffs_taken = 0 and faceoff_win_pct is null` is > 0.
- [ ] **Step 5: README:** how to run dbt (`set -a; . ../.env; set +a`; `uv sync`; `uv run dbt deps`; `uv run dbt build --profiles-dir .`), a list of the marts with one line each, and an example query: Slovak players' points last night (join `skater_game_stats` → `players` where `birth_country = 'SVK'` → `games` on the latest `game_date`).
- [ ] **Step 6: Commit** `[ADD] skater and goalie game stats marts`
