# Season Backfill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `uv run python -m ingest.backfill START END` stores every regular-season and playoff game in an inclusive NHL date range, resumably, then 2025-26 and 2026-27-to-date are actually backfilled.

**Architecture:** `run_day` changes from "save each row" to "save a batch atomically": it fetches a game's two responses first, then hands both to `save` in one call, which the real implementation wraps in one Postgres transaction. `run_day` returns a `DayResult` with counts and accepts a set of already-stored game ids to skip. A new `backfill.py` loops over dates, catches per-day failures and sums results. One autocommit connection per run.

**Tech Stack:** Python 3.13, httpx, psycopg 3, pytest, uv. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-15-season-backfill-design.md`

## Global Constraints

- Preseason = `gameType == 1` → skipped with `skip {id}: preseason`, checked before `gameState`. Types 2 and 3 are stored.
- The daily job (`ingest.games`) never skips already-stored games; only the backfill does.
- Progress line format: `YYYY-MM-DD: N stored, N already had, N skipped, N failed`.
- Postgres errors are never caught; only `httpx.HTTPError` (per game, and per day in the backfill).
- Connection: `psycopg.connect(..., autocommit=True)`, and each batch is in `with conn.transaction():`. Without autocommit, the first query opens an implicit transaction and every `transaction()` block becomes a savepoint that is only committed at the very end.
- Tests never use the network or Postgres. All run from `ingest/`: `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`.

## Review Focus

1. **Crash mid-run keeps what was committed** (Ctrl-C, Wi-Fi drop): rows of finished games stay, and a re-run reports them as "already had". This needs a real DB, so it's a manual step in Task 3.
2. **The daily job re-fetches a stored day** (stat corrections): it must not receive the stored-ids set. This is pinned by the default `already_stored=frozenset()` and `test_run_day_without_already_stored_fetches_everything` in Task 2.
3. **A range over the summer break** (July–Sept): each date saves an empty score row and prints zeros, and the exit code is 0. Pinned by `test_backfill_covers_every_date_inclusive` (empty days) in Task 3.
4. **A postponed game**: it shows up as `PPD` on its original date (skipped) and `OFF` on the new date (stored). Covered by the existing unfinished-skip test; no new test.
5. **End date before start date**: argparse error, exit 2, no requests. Test in Task 3.

---

### Task 1: Skip preseason games

**Files:**
- Modify: `ingest/src/ingest/games.py` (`split_games`), `ingest/tests/test_games.py`

**Interfaces:**
- Produces: `split_games` keeps its signature; preseason games appear in `skipped` as `(id, "preseason")`.

- [ ] **Step 1: Write the failing test**

```python
def test_split_games_skips_preseason_even_if_finished(score):
    score["games"][0]["gameType"] = 1          # state stays "OFF"
    score["games"][1]["gameType"] = 3          # playoffs are stored
    finished, skipped = split_games(score)
    assert finished == [2026020532, 2026020533, 2026020534, 2026020535]
    assert skipped == [(2026020531, "preseason")]
```

- [ ] **Step 2: Run** `uv run pytest tests/test_games.py -v`. Expected: the new test FAILS (531 appears in `finished`).
- [ ] **Step 3: Implement** the check in `split_games` (`PRESEASON = 1`).
- [ ] **Step 4: Run all checks.** Expected: all pass.
- [ ] **Step 5: Commit** `[ADD] Skip preseason games`

---

### Task 2: Atomic per-game saves, counts, already-stored skip, one connection

**Files:**
- Modify: `ingest/src/ingest/games.py`, `ingest/src/ingest/raw.py`, `ingest/src/ingest/standings.py`, `ingest/tests/test_games.py`

**Interfaces:**
- Consumes: `split_games` (Task 1).
- Produces (in `games.py`):
  - `Row` (re-exported from `raw`, see below): `tuple[str, httpx.Response]`, i.e. (endpoint, response)
  - `Save = Callable[[list[Row]], None]`: stores all rows, all or nothing
  - `@dataclass class DayResult: stored: int = 0; already: int = 0; skipped: int = 0; failed: list[int] = field(default_factory=list)` with `def line(self) -> str` → `"{stored} stored, {already} already had, {skipped} skipped, {len(failed)} failed"`
  - `run_day(day: date, fetch: Fetch, save: Save, already_stored: AbstractSet[int] = frozenset(), sleep: Callable[[float], None] = time.sleep) -> DayResult`
- Produces (in `raw.py`):
  - `connect() -> psycopg.Connection[Any]`: same env vars as today, `autocommit=True`
  - `save_rows(conn: psycopg.Connection[Any], rows: list[Row]) -> None`: INSERT each row inside one `with conn.transaction():`. `Row` is defined here and imported by `games.py`, so the import goes one way.
  - `stored_game_ids(conn: psycopg.Connection[Any]) -> set[int]`: ids whose play-by-play **and** boxscore rows both exist:
    ```sql
    SELECT substring(endpoint FROM '^/v1/gamecenter/(\d+)/')::bigint
    FROM raw.api_responses
    WHERE endpoint LIKE '/v1/gamecenter/%'
    GROUP BY 1
    HAVING count(DISTINCT endpoint) = 2
    ```
  - `save(endpoint, response)` is removed.

`run_day` order per game: if preseason/unfinished → `skipped += 1` (and print as today); elif id in `already_stored` → `already += 1`, no fetch, no print; else fetch play-by-play, fetch boxscore (0.5 s pause before each), then **one** `save([pbp_row, box_row])` → `stored += 1`. An `httpx.HTTPError` from either fetch → `failed`, and nothing saved for that game. The score row is its own `save([score_row])` call.

`games.main`: `with raw.connect() as conn, httpx.Client(...) as client:` → `run_day(day, make_fetch(client), partial(raw.save_rows, conn))`; print `f"{day}: {result.line()}"`; return 1 if `result.failed`. `standings.py`: use `connect` + `save_rows(conn, [(ENDPOINT, resp)])`, print `Uložené: {len(resp.content)} B`.

Test changes: `FakeApi.save(rows)` appends `[endpoint for endpoint, _ in rows]` to `self.batches`; keep a `saved` property that flattens `batches`, so existing assertions keep working. Existing tests read `.failed` off the result. `test_run_day_continues_after_failure_and_reports_it` flips its "half-stored is fine" line to `assert "/v1/gamecenter/2026020532/play-by-play" not in api.saved`.

- [ ] **Step 1: Update existing tests and write the new failing ones**

```python
def test_run_day_saves_each_game_as_one_batch(score):
    api = FakeApi(score)
    run_day(DAY, api.fetch, api.save, sleep=no_sleep)
    assert api.batches[0] == ["/v1/score/2026-12-14"]
    assert api.batches[1] == ["/v1/gamecenter/2026020531/play-by-play",
                              "/v1/gamecenter/2026020531/boxscore"]
    assert len(api.batches) == 1 + 5

def test_run_day_skips_already_stored(score):
    api = FakeApi(score)
    result = run_day(DAY, api.fetch, api.save, already_stored={2026020531, 2026020533}, sleep=no_sleep)
    assert not any("2026020531" in e or "2026020533" in e for e in api.fetched)
    assert (result.stored, result.already, result.skipped, result.failed) == (3, 2, 0, [])

def test_run_day_without_already_stored_fetches_everything(score):
    result = run_day(DAY, api.fetch, api.save, sleep=no_sleep)
    assert result.stored == 5 and result.already == 0

def test_run_day_counts_skipped(score):
    score["games"][0]["gameType"] = 1
    score["games"][1]["gameState"] = "LIVE"
    assert run_day(...).skipped == 2

def test_day_result_line():
    assert DayResult(stored=11, already=1, skipped=2, failed=[7]).line() == \
        "11 stored, 1 already had, 2 skipped, 1 failed"
```

- [ ] **Step 2: Run** `uv run pytest tests/test_games.py -v`. Expected: the new and updated tests FAIL (ImportError: `DayResult`).
- [ ] **Step 3: Implement** the `games.py` and `raw.py` changes, then `standings.py`.
- [ ] **Step 4: Run all checks.** Expected: all pass.
- [ ] **Step 5: Real run** (repo root: `docker compose up -d`; `set -a; . ./.env; set +a`; then from `ingest/`): `uv run python -m ingest.games 2026-12-14`. Expected: `2026-12-14: 5 stored, 0 already had, 0 skipped, 0 failed`, exit 0. Also run `uv run python -m ingest.standings`. Expected: exit 0.
- [ ] **Step 6: Commit** `[CHG] Save each game atomically over one connection`

---

### Task 3: Backfill command

**Files:**
- Create: `ingest/src/ingest/backfill.py`, `ingest/tests/test_backfill.py`
- Modify: `ingest/README.md` (usage and the completeness query below), `CLAUDE.md` (one line; it stays uncommitted, as before)

**Interfaces:**
- Consumes: `run_day`, `DayResult`, `Fetch`, `Save`, `make_fetch`, `BASE_URL` from `games`; `connect`, `save_rows`, `stored_game_ids` from `raw`.
- Produces:
  - `@dataclass class BackfillResult: stored: int = 0; already: int = 0; skipped: int = 0; failed_days: list[date] = field(default_factory=list); failed_games: list[int] = field(default_factory=list)` with property `ok: bool` (true when both failed lists are empty)
  - `run_backfill(start: date, end: date, fetch: Fetch, save: Save, already_stored: AbstractSet[int], sleep: Callable[[float], None] = time.sleep) -> BackfillResult`: every date from `start` to `end` inclusive; prints `f"{day}: {day_result.line()}"`, or `f"{day}: failed: {exc}"` on `httpx.HTTPError`.
  - `main(argv: list[str] | None = None) -> int`: positional `start` and `end` (`date.fromisoformat`); `end < start` → `parser.error(...)`; loads `stored_game_ids` once, then runs; prints `total: …` (same wording as `line()`, failed = number of failed games), plus `failed days: …` and `failed games: …` when not empty; returns `0 if result.ok else 1`.

`FakeApi` moves from `test_games.py` to `tests/conftest.py`, so both test files can use it (along with `no_sleep`).

- [ ] **Step 1: Write the failing tests**

```python
def test_backfill_covers_every_date_inclusive():
    api = FakeApi({"games": []})
    result = run_backfill(date(2026, 12, 12), date(2026, 12, 14), api.fetch, api.save, set(), sleep=no_sleep)
    assert api.fetched == ["/v1/score/2026-12-12", "/v1/score/2026-12-13", "/v1/score/2026-12-14"]
    assert result.ok

def test_backfill_failed_day_does_not_stop_the_run():
    api = FakeApi({"games": []}, broken={"/v1/score/2026-12-13"})
    result = run_backfill(date(2026, 12, 12), date(2026, 12, 14), ...)
    assert result.failed_days == [date(2026, 12, 13)]
    assert "/v1/score/2026-12-14" in api.fetched
    assert not result.ok

def test_backfill_sums_day_results(score):
    api = FakeApi(score, broken={"/v1/gamecenter/2026020532/boxscore"})
    result = run_backfill(DAY, DAY, api.fetch, api.save, {2026020535}, sleep=no_sleep)
    assert (result.stored, result.already, result.failed_games) == (3, 1, [2026020532])
    assert not result.ok

def test_backfill_main_rejects_end_before_start():
    with pytest.raises(SystemExit) as exc:
        main(["2026-12-14", "2026-12-01"])
    assert exc.value.code == 2
```

- [ ] **Step 2: Run** `uv run pytest tests/test_backfill.py -v`. Expected: FAIL (ModuleNotFoundError `ingest.backfill`).
- [ ] **Step 3: Implement** `backfill.py` and move `FakeApi`/`no_sleep` into `conftest.py`.
- [ ] **Step 4: Run all checks.** Expected: all pass.
- [ ] **Step 5: Resume check against the real DB** (env loaded, from `ingest/`): `uv run python -m ingest.backfill 2026-12-12 2026-12-14`. Expected: 12-14 shows `0 stored, 5 already had` (stored in Task 2), and exit 0. Run it again. Expected: every day shows `0 stored`, all "already had".
- [ ] **Step 6: Crash check:** start `uv run python -m ingest.backfill 2026-12-01 2026-12-11` and press Ctrl-C after the third day line. Re-run it. Expected: the days printed before the Ctrl-C report `0 stored`, everything is "already had", and the remaining days get stored. Exit 0.
- [ ] **Step 7: Commit** `[ADD] Season backfill command`
- [ ] **Step 8: Real backfill** (runs in the background, ~40 min): `uv run python -m ingest.backfill 2025-10-07 2026-06-30 && uv run python -m ingest.backfill 2026-09-29 2026-12-14`. Expected: exit 0 for both. If not, re-run the failing command once (it only fetches what's missing). Then run the completeness query for season 2025. Expected: 0 rows.

README completeness query:

```sql
-- Regular-season games missing for a season (2025 = 2025-26). Empty result = complete.
SELECT 2025020000 + n AS missing_game_id
FROM generate_series(1, 1312) AS n
WHERE NOT EXISTS (
    SELECT 1 FROM raw.api_responses
    WHERE endpoint = '/v1/gamecenter/' || (2025020000 + n) || '/boxscore'
);
```
