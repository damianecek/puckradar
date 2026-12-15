# Games Ingest (one day) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `uv run python -m ingest.games [YYYY-MM-DD]` stores the score response plus play-by-play and boxscore of every finished game of one NHL date in `raw.api_responses`.

**Architecture:** A pure function picks finished games out of the `/v1/score/{date}` payload. `run_day` drives fetch → save with `fetch`, `save` and `sleep` passed in, so tests use fakes and never touch the network or Postgres. `main` wires in a real `httpx.Client` and the existing Postgres insert (moved from `standings.py` to a shared `raw.py`).

**Tech Stack:** Python 3.13, httpx, psycopg 3, pytest, uv. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-15-games-ingest-design.md`

## Global Constraints

- Base URL `https://api-web.nhle.com`; endpoints `/v1/score/{date}`, `/v1/gamecenter/{id}/play-by-play`, `/v1/gamecenter/{id}/boxscore`.
- Finished = `gameState` in `{"OFF", "FINAL"}`. Anything else is skipped with a printed line `skip {id}: {gameState}`.
- Default date = yesterday in `America/New_York`.
- Pause 0.5 s between requests; one shared `httpx.Client` per run.
- `raw.api_responses` schema unchanged; append only.
- Tests never use the network or Postgres. All run from `ingest/`: `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`.

## Review Focus

1. **A day with no games** (All-Star break, Christmas): saves the score row, prints nothing else, exits 0. → test in Task 2.
2. **Play-by-play succeeds, boxscore fails**: the game is reported as failed (half-stored is fine: re-run fixes it, newest row wins). → test in Task 2.
3. **The score request itself fails**: there is nothing to continue with; the exception propagates and the process exits non-zero. → test in Task 2.
4. **Bad date argument** (`2026-13-40`, `yesterday`): argparse error, exit 2, no requests. → test in Task 3.
5. **Postgres down**: `psycopg` errors are *not* caught per game; the run crashes with a traceback (non-zero). Only `httpx.HTTPError` is treated as a per-game failure. Documented here, no test.

---

### Task 1: Finished-game selection + fixture

**Files:**
- Create: `ingest/tests/fixtures/score_2026-12-14.json` (copy of the real response, saved during planning at `/tmp/claude-1000/s/629286226641/scratchpad/score.json`; if gone, re-fetch `https://api-web.nhle.com/v1/score/2026-12-14`)
- Create: `ingest/src/ingest/games.py`
- Create: `ingest/tests/conftest.py`, `ingest/tests/test_games.py`
- Delete: `ingest/tests/test_main.py`; make `ingest/src/ingest/__init__.py` empty
- Modify: `ingest/pyproject.toml`: `[project.scripts] ingest = "ingest.games:main"`

**Interfaces:**
- Produces: `split_games(score: dict[str, Any]) -> tuple[list[int], list[tuple[int, str]]]` returning `(finished_ids, skipped)`, where `skipped` is `(id, gameState)` pairs, both in payload order.
- Produces: pytest fixture `score() -> dict[str, Any]` in `conftest.py`, loading the JSON file (fresh copy each test, so tests may mutate it).

The fixture holds 5 games, ids `2026020531`–`2026020535`, all `"OFF"`.

- [ ] **Step 1: Write the failing tests**

```python
def test_split_games_all_finished(score):
    finished, skipped = split_games(score)
    assert finished == [2026020531, 2026020532, 2026020533, 2026020534, 2026020535]
    assert skipped == []

def test_split_games_skips_unfinished(score):
    score["games"][1]["gameState"] = "LIVE"
    score["games"][3]["gameState"] = "PPD"
    score["games"][4]["gameState"] = "FINAL"
    finished, skipped = split_games(score)
    assert finished == [2026020531, 2026020533, 2026020535]
    assert skipped == [(2026020532, "LIVE"), (2026020534, "PPD")]

def test_split_games_no_games():
    assert split_games({"games": []}) == ([], [])
```

- [ ] **Step 2: Run** `uv run pytest tests/test_games.py -v`. Expected: FAIL (ImportError: `split_games`).
- [ ] **Step 3: Implement `split_games` in `games.py`.** Delete the hello-world `main` and its test, and point the script entry at `ingest.games:main` (that `main` arrives in Task 3, so until then `uv run ingest` is broken; nothing calls it).
- [ ] **Step 4: Run all checks** (Global Constraints command). Expected: all pass.
- [ ] **Step 5: Commit** `[ADD] Pick finished games from NHL score response`

---

### Task 2: `run_day`: fetch and save one day

**Files:**
- Modify: `ingest/src/ingest/games.py`, `ingest/tests/test_games.py`

**Interfaces:**
- Consumes: `split_games` (Task 1).
- Produces:
  - `Fetch = Callable[[str], httpx.Response]` (takes the endpoint path, raises `httpx.HTTPError` on failure)
  - `Save = Callable[[str, httpx.Response], int]`
  - `run_day(day: date, fetch: Fetch, save: Save, sleep: Callable[[float], None] = time.sleep) -> list[int]` returns failed game ids.

Order of work: fetch + save score; for each finished id: `sleep(0.5)`, fetch + save play-by-play, `sleep(0.5)`, fetch + save boxscore. The first `httpx.HTTPError` for a game marks it failed and moves on to the next game. Skipped games print `skip {id}: {state}`; at the end, failed ids print `failed {id}`.

Test helpers (in the test file): a fake `fetch` that records endpoints and returns `httpx.Response(200, json=score_or_{}, request=httpx.Request("GET", "https://x" + endpoint))`, raising `httpx.ConnectError("boom")` for endpoints in a given set; a fake `save` that records endpoints; `sleep=lambda s: None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_run_day_saves_score_then_both_endpoints_per_game(score):
    # fake fetch returns `score` for /v1/score/2026-12-14
    failed = run_day(date(2026, 12, 14), fetch, save, sleep=no_sleep)
    assert failed == []
    assert saved[0] == "/v1/score/2026-12-14"
    assert saved[1:3] == ["/v1/gamecenter/2026020531/play-by-play",
                          "/v1/gamecenter/2026020531/boxscore"]
    assert len(saved) == 1 + 2 * 5

def test_run_day_skips_unfinished(score, capsys):
    score["games"][0]["gameState"] = "LIVE"
    run_day(...)
    assert not any("2026020531" in e for e in fetched)
    assert "skip 2026020531: LIVE" in capsys.readouterr().out

def test_run_day_continues_after_failure_and_reports_it(score):
    # fetch raises for "/v1/gamecenter/2026020532/boxscore"
    failed = run_day(...)
    assert failed == [2026020532]
    assert "/v1/gamecenter/2026020532/play-by-play" in saved      # half-stored is fine
    assert "/v1/gamecenter/2026020535/boxscore" in saved          # later games still done

def test_run_day_no_games():
    failed = run_day(..)  # score payload {"games": []}
    assert failed == [] and saved == ["/v1/score/2026-12-14"]

def test_run_day_score_failure_propagates():
    # fetch raises for "/v1/score/2026-12-14"
    with pytest.raises(httpx.HTTPError):
        run_day(...)
    assert saved == []

def test_run_day_pauses_between_requests(score):
    pauses = []
    run_day(..., sleep=pauses.append)
    assert pauses == [0.5] * (2 * 5)
```

- [ ] **Step 2: Run** `uv run pytest tests/test_games.py -v`. Expected: the new tests FAIL (ImportError: `run_day`).
- [ ] **Step 3: Implement `run_day`** as described above.
- [ ] **Step 4: Run all checks.** Expected: all pass.
- [ ] **Step 5: Commit** `[ADD] Ingest one day of games with per-game failure handling`

---

### Task 3: CLI, shared Postgres save, real run

**Files:**
- Create: `ingest/src/ingest/raw.py` (move `save` here from `standings.py`; `standings.py` imports it)
- Modify: `ingest/src/ingest/games.py`, `ingest/tests/test_games.py`, `ingest/README.md` (one usage line), `CLAUDE.md` (one line under Current state: `ingest.games` stores a day's finished games)

**Interfaces:**
- Consumes: `run_day`, `Fetch` (Task 2).
- Produces:
  - `raw.save(endpoint: str, response: httpx.Response) -> int` (unchanged body from `standings.save`)
  - `default_day(now: datetime) -> date`: `now` must be timezone-aware; convert to `ZoneInfo("America/New_York")`, minus one day.
  - `main(argv: list[str] | None = None) -> int`: argparse, optional positional `date` parsed with `date.fromisoformat`; builds `httpx.Client(base_url=BASE_URL, timeout=10, follow_redirects=True)` in a `with`, whose fetch does `client.get(endpoint)` + `raise_for_status()`; calls `run_day(day, fetch, raw.save)`; returns `1` if any failed, else `0`.
  - `if __name__ == "__main__": sys.exit(main())`

- [ ] **Step 1: Write the failing tests**

```python
def test_default_day_uses_new_york_calendar():
    # 03:00 in Bratislava on Dec 15 is 21:00 Dec 14 in New York, so "yesterday" is Dec 13
    assert default_day(datetime(2026, 12, 15, 2, 0, tzinfo=UTC)) == date(2026, 12, 13)
    assert default_day(datetime(2026, 12, 15, 12, 0, tzinfo=UTC)) == date(2026, 12, 14)

def test_main_rejects_bad_date():
    with pytest.raises(SystemExit) as exc:
        main(["2026-13-40"])
    assert exc.value.code == 2
```

- [ ] **Step 2: Run** `uv run pytest tests/test_games.py -v`. Expected: the new tests FAIL (ImportError).
- [ ] **Step 3: Implement** `raw.py`, `default_day` and `main`. Update `standings.py`'s import.
- [ ] **Step 4: Run all checks.** Expected: all pass.
- [ ] **Step 5: Real run against local Postgres** (from the repo root: `docker compose up -d`; with `.env` loaded, from `ingest/`): `uv run python -m ingest.games 2026-12-14`. Expected: exit 0. Then:
  `docker compose exec db psql -U $POSTGRES_USER -d $POSTGRES_DB -c "select endpoint from raw.api_responses where fetched_at > now() - interval '5 min' order by id"`
  Expected: 11 rows (1 score + 5 × play-by-play/boxscore).
- [ ] **Step 6: Commit** `[ADD] games CLI and shared raw save`
