# Fantasy Football Ingestion Service (FastAPI)

Batch ingestion job that pulls player metadata from Sleeper and weekly stats from
nflverse (`nflreadpy`), reconciles the two ID systems, and writes into SQL Server.
This service **writes to SQL Server directly** — ASP.NET never calls it live; it just
reads the `WeeklyStats` / `Players` tables this job populates. See `/ingest/run` for
the one exception (an on-demand manual trigger, e.g. for testing or a mid-week refresh).

## Why a crosswalk table?

Sleeper and nflverse use different player IDs. Your `Players`/`WeeklyStats` tables are
keyed on Sleeper's `player_id` (since that's your primary source for rosters/metadata),
but nflverse's weekly stats come keyed on GSIS id. `PlayerIdMap` bridges the two — see
the docstring in `app/db_models.py` for the `CREATE TABLE` statement to add in SSMS.

## Setup

1. Add the `PlayerIdMap` table to your schema (see `app/db_models.py` docstring).
2. Install the ODBC Driver 18 for SQL Server on your machine (required by `pyodbc`):
   - Windows: usually already present with SQL Server tools/SSMS.
   - Mac/Linux: see Microsoft's `msodbcsql18` install docs for your OS.
3. Copy `.env.example` to `.env` and fill in your real connection details.
4. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
5. **Before running a full backfill**, open a notebook and sanity-check nflreadpy's
   actual column names — they've shifted across versions before:
   ```python
   import nflreadpy as nfl
   df = nfl.load_player_stats([2025], summary_level="week")
   print(df.columns)
   ```
   Compare against `COLUMN_MAP` in `app/ingestion/transform.py` and
   `fetch_id_crosswalk()` in `app/ingestion/nflverse_client.py`, and adjust if needed.
6. Run the service:
   ```
   uvicorn app.main:app --reload
   ```
7. Kick off your first backfill (pulls all seasons in `BACKFILL_SEASONS`):
   ```
   curl -X POST http://localhost:8000/ingest/run
   ```
   Or just the current season:
   ```
   curl -X POST "http://localhost:8000/ingest/run?season=2026"
   ```

## What happens on each run

1. `sync_teams` — seeds/refreshes the `Teams` dimension table (static list, cheap)
2. `sync_players` — upserts `Players` from Sleeper's player pool (QB/RB/WR/TE/K/DEF only)
3. `sync_id_crosswalk` — refreshes `PlayerIdMap` from nflverse's ID mapping data
4. `fetch_schedules` → `transform_games` → `upsert_games` — populates `Games` (matchups, scores, Vegas lines)
5. `fetch_weekly_stats` → `transform_weekly_stats` → `upsert_weekly_stats` — populates `PlayerWeeklyStats` (passing/rushing/receiving counting stats + EPA/air yards efficiency metrics)
6. `fetch_opportunity` → `transform_opportunity` → `upsert_opportunity` — populates `PlayerWeeklyOpportunity` (target share, air yards share, WOPR, expected fantasy points — usage-based features that are more stable predictors than raw points)
7. `fetch_injuries` → `transform_injuries` → `upsert_injuries` — populates `PlayerInjuries` (weekly report status)

## Draft-prep data (season aggregates, draft capital, combine, ADP)

Separate from the nightly weekly pipeline, since this data barely changes:
```
curl -X POST http://localhost:8000/ingest/draft-data
```
Run `/ingest/run` at least once first — this depends on `Players` and `PlayerIdMap`
already being populated. See `migration_004_draft_tables.sql` for the schema,
and **run `migration_005_widen_playeridmap.sql` first** — combine and ranking
data don't join through GSIS/Sleeper ids at all, they need the wider PFR/
FantasyPros id columns that migration adds.

**Verified against real nflreadpy output** (as of testing on 2025 data):
- `load_seasonal_data()` doesn't exist — season aggregates come from
  `load_player_stats(seasons, summary_level="reg")` instead (fixed in `nflverse_client.py`).
- `load_draft_picks()` matched the original design exactly — carries `gsis_id` directly.
- `load_combine()` has **no gsis_id at all**, only `pfr_id` — join goes through
  `PlayerIdMap.PfrId` now (see migration 005).
- `load_ff_rankings()` needed the biggest rework: no `gsis_id`/`sleeper_id`/`adp`
  fields exist. The join key is FantasyPros' own `id`, matched against
  `PlayerIdMap.FantasyProsId`. There's no literal ADP number either — `ecr`
  (Expert Consensus Rank), `best`/`worst` (range across experts), and
  `player_owned_avg` (rostership %) are what's actually available, and are
  what gets stored instead.

## Team stats (weekly and season)

Added via `migration_006_team_stats.sql`. Weekly team stats run inside the
main `/ingest/run` pipeline (they change as often as player weekly stats);
season team stats run inside `/ingest/draft-data` alongside player season
stats. No new ID crosswalk needed — team codes are already consistent
across `Teams`/`Games`/`Players`.

**UNVERIFIED** — `load_team_stats()` is assumed to share the same column
set as `load_player_stats()`, just aggregated by team instead of by player.
This is a reasonable bet given how nflverse structures these two functions,
but check it before trusting `TEAM_STAT_COLUMN_MAP`/`TEAM_SEASON_STAT_COLUMN_MAP`
in `transform.py`:
```python
print(nfl.load_team_stats([2025], summary_level="week").columns)
```
Note also that `TeamWeeklyStats`/`TeamSeasonStats` store each team's own
offensive/defensive production, not "yards allowed" — nflverse doesn't
appear to expose a direct "allowed" stat set, so opponent-strength features
would need to be derived by joining a team's row against what their
opponent produced in the same `GameId`.

## Scheduling

A nightly job (4am, configurable in `app/scheduler.py`) re-runs the full pipeline for
`BACKFILL_SEASONS` automatically — mainly useful during the season to pick up the
latest week's stats as they land upstream in nflverse. Disable via `ENABLE_SCHEDULER=false`.

## Next steps

- This only populates raw data (`Players`, `WeeklyStats`). The ML training/scoring
  side (Jupyter notebooks -> trained model -> `MLModels`/`PlayerProjections` tables)
  is a separate job, not covered here.
- Consider adding retry/backoff around the Sleeper and nflverse HTTP calls for
  production resilience.
