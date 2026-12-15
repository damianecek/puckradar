# M2 — Data models (dbt) + player nationality — design

## Why

The website (M3), the xG model (M6) and predictions need clean, typed tables, not raw API JSON.
M2 turns `raw.api_responses` into a small set of marts and adds player nationality (needed for
"Slovaks last night"). The roadmap's M2: dbt project, staging (games, players, events), marts
(player game stats, shots), dbt tests, player nationality.

## Goals

- `ingest.players`: store `/v1/player/{id}/landing` for every player seen in a stored boxscore.
- A dbt project in `transform/` that builds the marts below from the raw table with one
  `dbt build`, with tests that catch broken parsing.

## Non-goals

Migrations, Pydantic validation, a shootout table, running dbt against a database in CI, the
website, xG, team/season aggregates.

## Anti-goals

- A mart that silently double-counts a game because raw has duplicate rows.
- Shot coordinates that put half a team's shots on the wrong end of the rink.
- Strength labels that are quietly wrong (they feed xG later).

## Part 1: `ingest.players`

- New module `ingest/src/ingest/players.py`, run as `uv run python -m ingest.players`.
- Player ids to fetch = every `playerId` in stored boxscores
  (`payload->'playerByGameStats'->{homeTeam,awayTeam}->{forwards,defense,goalies}[*]`) minus ids
  already stored as `/v1/player/{id}/landing`. Both computed in SQL in `raw.py`.
- Fetch each missing one (0.5 s pause, shared `make_fetch`), save each as its own row
  (`save_rows(conn, [row])`). A failed player is recorded and the run continues; exit 1 at the
  end if any failed. One progress line every 100 players and a summary.
- Re-running only fetches players still missing. Existing landing rows are not refreshed (birth
  country and birth date don't change; refreshing is a later concern).

## Part 2: dbt project

### Setup

- `transform/`: its own uv project (Python 3.13) with `dbt-core` and `dbt-postgres`, separate from
  `ingest/`.
- `transform/profiles.yml` inside the project (no `~/.dbt`), reading `POSTGRES_*` with
  `env_var()`; host/port default to localhost/5432 like `raw.connect`. Run from `transform/` with
  `--profiles-dir .`.
- Source: `raw.api_responses`. Staging models → schema `staging`, as views. Marts → schema
  `marts`, as tables. (Override dbt's default `<target>_<custom>` schema naming so the schemas
  are literally `staging` and `marts`.)
- CI: a new job running `uv run dbt parse` in `transform/` (dummy env vars; parse needs no DB).

### Dedupe rule (decided in the first session)

Raw is append-only. Staging keeps the **newest** row (`max(fetched_at)`, ties by `id`) per
endpoint. Score rows (`/v1/score/...`) are not used by M2.

### Staging (views)

- `stg_play_by_play`: newest play-by-play per game: `game_id`, full payload.
- `stg_boxscore`: newest boxscore per game.
- `stg_player_landing`: newest landing per player.
- `stg_plays`: one row per element of `plays` in `stg_play_by_play`, with game id, home/away team
  ids, `event_id`, `type_desc_key`, period number and type, `time_in_period`, `situation_code`,
  `home_team_defending_side`, `details` (jsonb).

### Marts (tables)

**`teams`**: one row per team id seen in games: `team_id`, `abbrev`, `name` (from
`placeName.default` + `commonName.default`, e.g. "Ottawa Senators"). If a team's abbrev/name changes
over time, the most recent game wins.

**`players`**: one row per player from `stg_player_landing`: `player_id`, `first_name`,
`last_name` (`.default`), `position`, `shoots_catches`, `birth_date`, `birth_country` (3-letter
code as given, e.g. `SVK`, `CAN`), `headshot_url`. Players with no landing row yet still appear
(from boxscores) with null bio columns, so joins never lose shots or stats.

**`games`**: one row per game: `game_id`, `season` (e.g. 20252026), `game_type` (`regular` for 2,
`playoff` for 3), `game_date` (payload `gameDate`, the NHL/Eastern calendar date), `home_team_id`,
`away_team_id`, `home_score`, `away_score` (final, from play-by-play `homeTeam.score` /
`awayTeam.score`, which includes the shootout-winner goal), `outcome` (`gameOutcome.lastPeriodType`:
REG/OT/SO), `venue` (`venue.default`).

**`shots`**: one row per event with `type_desc_key` in goal / shot-on-goal / missed-shot /
blocked-shot, excluding `periodType = 'SO'`:
- ids: `game_id`, `event_id` (unique together), `period`, `period_type` (REG/OT),
  `time_in_period`
- who (verified on stored data: for all four types, including blocked shots, `eventOwnerTeamId`
  is the shooting team): `shooter_id` (`scoringPlayerId` for goals, `shootingPlayerId` otherwise), `team_id`
  (`eventOwnerTeamId`), `goalie_id` (`goalieInNetId`, null into an empty net)
- what: `shot_result` (`goal`, `on_net`, `missed`, `blocked`), `is_goal`, `shot_type`
- where: `x`, `y` (raw), `x_norm`, `y_norm` (normalized so the shooting team attacks toward
  +x). The rule, verified on stored data: the shooting team attacks toward +x when
  (shooter is home and `homeTeamDefendingSide = 'left'`) or (shooter is away and it is `'right'`).
  Otherwise multiply both x and y by -1, which is a 180° rotation and keeps left and right true.
  About 3% of shots land on the "wrong" side after this. Those are real long shots from the
  shooter's own half.
- context: `strength`, `empty_net` (see below)

**Strength.** `situationCode` is 4 digits: away goalie in net (1/0), away skaters, home skaters,
home goalie in net (1/0). From the shooting team's view, with own/opp skaters and opp goalie:
- `empty_net` = opponent goalie digit is 0
- `strength`, applied in this order:
  1. penalty shot (code `1010` or `0101`) → `other`
  2. own = opp skaters, both 3–5, both goalies in net → `5v5` / `4v4` / `3v3`
  3. own ≠ opp, both at most 5 → `PP` if own > opp, `SH` if own < opp (whether or not a goalie is
     pulled, e.g. `0541` away shooter → `PP`)
  4. anything else → `other` (e.g. 6v5 extra attacker)
- Codes seen in stored goals: 1551 (most), 1451, 1541, 0651, 1560, 1331, 1010, 0101.

**`skater_game_stats`**: one row per skater per game from `stg_boxscore`
(`forwards` + `defense`, both teams): `game_id`, `player_id`, `team_id`, `position`, `goals`,
`assists`, `points`, `shots` (`sog`), `toi_seconds` (from `"MM:SS"`), `plus_minus`, `hits`,
`blocked_shots`, `pim`, `pp_goals`, `faceoffs_won`, `faceoffs_taken` (counted from play-by-play
`faceoff` events' `winningPlayerId`/`losingPlayerId`, because the boxscore only gives a percentage
that is 0 both for "won none" and "took none"), `faceoff_win_pct` (`won / taken`, null when
taken = 0),
`shifts`, `giveaways`, `takeaways`.

**`goalie_game_stats`**: one row per goalie per game: `game_id`, `player_id`, `team_id`, `saves`,
`shots_against`, `goals_against`, `save_pct`, `toi_seconds`, `starter`, `decision` (W/L/O or null).

### Tests

- `unique` + `not_null` on every key (`teams.team_id`, `players.player_id`, `games.game_id`,
  `shots (game_id, event_id)`, `skater_game_stats (game_id, player_id)`,
  `goalie_game_stats (game_id, player_id)`).
- `relationships`: shots → games, shots.shooter_id → players, stats → games/players,
  games → teams.
- `accepted_values`: `shots.strength`, `shots.shot_result`, `games.game_type`, `games.outcome`.
- Singular test, **goals match score**: for every game with `outcome <> 'SO'`, the number of
  `shots` with `is_goal` per team equals that team's final score.
- Strength decoding: a dbt unit test (dbt ≥ 1.8 `unit_tests:`) on the strength logic with
  fixed inputs: 1551 home/away → 5v5; 1451 home shooter → PP, away shooter → SH; 0651 home
  shooter → `empty_net` true; 1010 → other.
- Season completeness stays the README SQL query (the backfill may still be running).

## Approaches considered

- **dbt in its own `transform/` project (chosen)** vs adding dbt to `ingest/`: keeps ingest's
  dependency tree and CI small; dbt is a separate tool with its own lifecycle.
- **Staging as views, marts as tables (chosen)** vs all tables: views are always fresh and cost
  nothing; marts are what the website queries, so they should be fast.
- **Nationality now (chosen)** vs in M3: it's on the M2 list and makes `players` complete.

## Calls made after the builder check

- Blocked-shot ownership checked on 29,403 stored blocked shots: owner = shooter's team in every
  case, so `team_id`, normalization and strength need no special case.
- Penalty-shot rule made explicit (step 1 above), matching the approved "1010 → other".
- Faceoff counts come from play-by-play (see `skater_game_stats`).

## Left to the builder

Exact SQL style, macro for `"MM:SS"` → seconds (or inline), model file layout within
`models/staging` and `models/marts`, column descriptions, README wording.
