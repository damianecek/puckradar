# M3 — API + public website — design

## Why

PuckRadar becomes a public NHL site that people reach mainly from Google. There are three
entry points:

- **The home page** (`puckradar` itself): games that are on today or coming up, and past games
  below.
- **A game page**: what someone lands on after searching for a specific game. It has stats and
  shot maps, and predictions later.
- **Country pages**: "Slovaci v NHL", "Slovaks in NHL", "Finns in NHL", "Swedes in NHL",
  "Czechs in NHL", and so on. Each is the landing page for that search. "Slovaks last night" is
  part of the Slovak country page, not the home page.

Because traffic comes from search, every page must reach the browser (and Google) as finished
HTML with its own title and description. That is why the web app renders on the server.

## Goals

- A read-only **FastAPI** service over the existing `marts` tables.
- A **Next.js** (App Router, TypeScript) website with Slovak and English versions: the home
  page, game pages, player pages and country pages, plus a D3 shot map.
- **Upcoming games**: ingest the NHL schedule so the home page can show games that haven't been
  played yet.
- **Dockerfiles** for ingest, api and web, all runnable together with local `docker compose`.

## Non-goals (later milestones)

- Live scores and in-game updates (M8). Today's games show as scheduled until ingest runs
  again after they finish.
- Predictions and xG (M6). The game page has no predictions section yet.
- Deployment, HTTPS and scheduled ingest (M4).
- Team pages, standings, search, user accounts.
- A read-only DB role (M7). The API uses the existing credentials, and its queries only read.
- Pydantic validation of NHL responses, and refreshing stored player landing pages.

## Anti-goals

- **Pages Google sees as empty.** The content of every page must already be in the server's
  HTML, not filled in by JavaScript afterwards. The shot map is the only part that may draw in
  the browser, and the page text around it still describes the game.
- **Slovak pages that read like a machine translation.** All UI text is written by hand in both
  languages.
- **A shot map with shots at the wrong end of the rink.** The map uses the mart's normalized
  coordinates (`x_norm`, `y_norm`, where each team attacks the same end) and is checked against
  real games.
- **A scheduled game shown as finished, or a score that doesn't exist.** A game counts as
  finished only when it is in `marts.games`.

## Approaches considered

| | How it works | Trade-off |
|---|---|---|
| **A. Next.js + FastAPI (chosen)** | Next.js renders pages on the server from FastAPI data. The shot map is a browser-side React/D3 component. | Keeps the planned React + TypeScript and makes room for live cards in M8. Two services to run, and more framework to learn. |
| B. Astro + React parts + FastAPI | Mostly static HTML, with JavaScript only for interactive parts. | Fastest pages, and SEO comes easily. Feels bolted on once live updates arrive. |
| C. FastAPI + Jinja templates | One Python service builds the HTML. | Simplest. Drops React/TS, and every interactive feature becomes hand-written JS. |

A plain React + Vite app (the roadmap's original plan) was rejected because it builds pages in
the browser, which ranks poorly in search. The user chose **A**.

## Languages and URLs

- Every page exists under `/sk/...` and `/en/...`. `/` redirects to `/sk` when the browser
  prefers Slovak, and to `/en` otherwise.
- Every page sets `<link rel="alternate" hreflang>` for its other language and a canonical URL.
  The site serves `sitemap.xml` (every game, player and country page in both languages) and
  `robots.txt`.
- Each page has its own `<title>` and meta description in its language, e.g.
  "Slováci v NHL — štatistiky a výsledky | PuckRadar" or
  "Boston Bruins vs Toronto Maple Leafs, 14 Dec 2026 — stats and shot map | PuckRadar".
- UI text comes from two dictionaries, `sk` and `en`. Team and player names stay as the NHL
  gives them.

| Page | Slovak | English |
|---|---|---|
| Home | `/sk` | `/en` |
| Games on a date | `/sk/zapasy/2026-12-14` | `/en/games/2026-12-14` |
| Game | `/sk/zapas/2025020456-bos-tor-2026-12-14` | `/en/game/2025020456-bos-tor-2026-12-14` |
| Player | `/sk/hrac/8478402-connor-mcdavid` | `/en/player/8478402-connor-mcdavid` |
| Country | `/sk/slovaci-v-nhl` | `/en/slovaks-in-nhl` |

In game and player URLs only the leading id is read. Any other text after it redirects
permanently to the canonical URL, so links stay valid when names change.

## Pages

### Home

```
┌ PuckRadar ─────────────────────────────── SK | EN ┐
│ DNES / TODAY                                       │
│ [BOS – TOR 19:00] [NYR – NJD 19:30] [EDM – CGY …]  │
│ NAJBLIŽŠIE / UPCOMING                              │
│ [17.12 …] [17.12 …]                                │
│ ODOHRANÉ / PAST GAMES                              │
│ 15.12  EDM 4–3 CGY (OT) · COL 2–5 DAL · …          │
│ 14.12  …                         [staršie / older] │
└────────────────────────────────────────────────────┘
```

- **Game cards** (today and the next few days): team abbreviations and logos, start time (see
  "Dates and times" below), and the score once the game is finished. Each card links to its game page.
- **Past games**: the last 7 game dates, grouped by date, with the final score and OT or SO.
  "Older" goes to the games-on-a-date page, which has previous and next date links.
- Links to the country pages appear in the header or footer.

### Game page

- **Finished game:**
  - Final score and OT or SO, date, venue.
  - A list of goals: period, time, scorer, strength.
  - Box score for both teams: skaters (G, A, P, shots, TOI, +/−, hits, blocks, PIM) and goalies
    (SA, SV, SV%, GA, TOI, decision).
  - One shot map per team, which can be filtered by strength (all, even, power play,
    short-handed).
- **Game not played yet:** teams, start time and venue, and a line saying stats appear after the
  game.

### Player page

- Bio: headshot, position, shoots or catches, birth date, birth country with a link to its
  country page.
- Totals for the current season: skaters GP/G/A/P/shots/avg TOI/+/−; goalies GP/SV%/GAA/W-L.
- A game log for the current season, newest first, each row linking to the game page.
- A shot map of all the player's shots this season, with goals highlighted, filterable by
  strength. Goalies get no shot map.

### Country page (e.g. Slovaks in NHL)

- **Intro:** a hand-written heading and one sentence in each language ("Slováci v NHL",
  "Slovaks in the NHL").
- **Last game day:** the most recent date with finished games. Each player from that country
  who played gets one line: name, team vs opponent, score, and their stat line. If none played,
  the page says so and names that date.
- **This season:** a skaters table sorted by points (GP, G, A, P, avg TOI) and a goalies table
  (GP, SV%, GAA, W-L). Each player links to their player page.
- **Which countries get a page:** every birth country with at least 5 players in
  `marts.players` (14 today: CAN, USA, SWE, RUS, FIN, CZE, CHE, SVK, BLR, DEU, LVA, DNK, NOR,
  AUT). Names and slugs in both languages come from a hand-written config in the web app. A
  country missing from the config has no page.
- **Nationality means birth country.** A player born outside the country they play for isn't
  listed. Hand-made corrections are out of scope.

"Current season" means the highest `season` in `marts.games`.

**Dates and times (the user's decision):**
- **Dates follow the NHL's own game date (US time) everywhere:** URLs, the games-on-a-date
  pages, "today" and "upcoming" on the home page, and the country pages' "last game day".
  "Today" means today's date in America/New_York.
- **Start times are written into the server HTML in a fixed zone:** Europe/Bratislava on `/sk`,
  America/New_York on `/en`. A small script in the browser then rewrites them into the visitor's
  own time zone.

**Season totals and game logs cover the regular season only.** Once a season has playoff games,
player and country pages show a separate playoff table below the regular-season one. (Claude's
call: this is how the NHL reports stats.)

**Players whose landing page hasn't been fetched yet:**
- `ingest.players` becomes part of the routine run, after `ingest.games`. It only fetches
  players that are missing, so it is cheap.
- Until a player's landing page is stored, the `players` mart falls back to the name and
  position from the boxscore, so box scores never show a nameless row.
- Birth country stays empty until the landing page is stored, so such a player only appears on
  a country page after the next run.

(Claude's call.)

## Data: upcoming games

Ingest currently stores only finished games.

- **New `ingest.schedule`:** fetch `/v1/schedule/{today}`, which returns about one week of
  games, and store it in `raw.api_responses` like the other endpoints. Run it alongside
  `ingest.games`.
- **New dbt staging model** `stg_schedule`: one row per game from the newest schedule response,
  NHL game types 2 and 3 only.
- **New mart `schedule`:** `game_id, season, game_type, game_date, start_time_utc, home_team_id,
  away_team_id, venue, game_state`, with tests (unique and not-null `game_id`).
- **Home page cards** come from `schedule` for dates today or later, joined with `games` so
  that a game already ingested as finished shows its final score.

## API (FastAPI)

- New uv project `api/`, with the same tooling as `ingest` (ruff, strict mypy, pytest) and the
  same CI and pre-commit checks.
- It reads `marts` only, through psycopg, with SQL written in the code. Responses are Pydantic
  models, so OpenAPI is complete.
- It takes its DB settings from `.env`.

Endpoints, all `GET` (`season` defaults to the current season):

| Endpoint | Returns |
|---|---|
| `/games?date=YYYY-MM-DD` | that date's finished games with teams and scores |
| `/games/recent?dates=7` | finished games for the last N game dates, grouped by date |
| `/games/upcoming?days=7` | scheduled games from today on, with the final score when the game is in `games` |
| `/games/{game_id}` | game header, goals, skater and goalie box scores for both teams, all shots; 404 if unknown; schedule data only if not played |
| `/players/{player_id}?season=` | bio, season totals, game log |
| `/players/{player_id}/shots?season=` | that player's shots |
| `/countries/{code}?season=` | last game day lines plus season skater and goalie tables for that birth country |
| `/teams` | id, abbrev, name |

- **Tests:** pytest against a real Postgres. Each test run creates the `marts` tables it needs
  and fills them with a few hand-written rows. CI gets a Postgres service container for this.
- **TypeScript types for the web app** are generated from the OpenAPI schema (e.g. with
  `openapi-typescript`) and committed.

## Web (Next.js)

- New `web/` folder: Next.js App Router, TypeScript.
- Server components fetch from the API using `API_URL`. Caching:
  - home page and date pages: refresh every 5 minutes
  - game and player pages: every hour
  - country pages: every 15 minutes
- **Shot map:** a client component with D3 on SVG.
  - It draws the rink in NHL coordinates (x −100..100, y −42.5..42.5) and shows each team
    attacking the right-hand end.
  - Goals and other shots use different marks, and hovering a shot shows shooter, type, period
    and time.
  - The page renders the surrounding stats on the server, so the page is complete without the
    map.
- **Tests:** unit tests for URL building and parsing and for the country config. A
  `next build` in CI.

## Docker

- One Dockerfile each for `ingest`, `api` and `web`.
- `docker-compose.yml` gains `api` and `web` services next to `db`, so `docker compose up`
  serves the site locally.
- `ingest` gets an image and a compose service under a profile, run on demand with
  `docker compose run ingest ...`.
- Compose uses the same `.env`.

## Left to the builder

Styling approach, component structure, the i18n mechanism (a small hand-rolled dictionary or a
library), the exact page copy (written in both languages, not machine-translated), team logos
(NHL's logo URLs, hot-linked), how SQL is organized in the API, error pages, and the order the
work is split into PRs.
