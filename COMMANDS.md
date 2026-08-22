# DraftApp — Commands Runbook

Every command used to set up and run this project, in the order you'd typically
need them. Keep this updated as new pieces get added.

Assumed folder layout:
```
C:\DraftApp\
├── FantasyFootball.Api\   (ASP.NET Web API)
├── fantasy-ingestion\     (FastAPI ingestion service)
├── client\                (React frontend)
├── docker-compose.yml
└── .env                   (copied from .env.example, real secrets)
```

---

## One-time installs (do these once per machine)

| Tool | Check if installed | Install from |
|---|---|---|
| .NET 8 SDK | `dotnet --version` | https://dotnet.microsoft.com/download |
| Node.js (LTS) | `node -v` / `npm -v` | https://nodejs.org |
| Python 3.12 | `python --version` | https://python.org |
| ODBC Driver 18 for SQL Server | check `odbcad32.exe` → Drivers tab | https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server |
| Docker Desktop (optional, see below) | `docker --version` | https://www.docker.com/products/docker-desktop |

---

## Option A — Running everything natively (no Docker)

### ASP.NET API
```
cd C:\DraftApp\FantasyFootball.Api
dotnet restore
dotnet run
```
Runs at `http://localhost:5080`. Swagger UI at `/swagger`.

### FastAPI ingestion service

Uses a virtual environment (`.venv`) to keep this project's Python packages
isolated from anything else on your machine, and to avoid a Windows long-path
issue that some packages (like jupyterlab) hit inside deeply-nested Microsoft
Store Python install paths.

**One-time setup:**
```
cd C:\DraftApp\fantasy-ingestion
python -m venv .venv
```

**Every time you open a new terminal to work on this project**, activate the
venv first — your prompt should show `(.venv)` once it's active:

- In **Command Prompt** (this is what worked on this machine):
  ```
  .venv\Scripts\activate.bat
  ```
- In **PowerShell** (only works if you've enabled local scripts — see
  Troubleshooting below):
  ```
  .venv\Scripts\activate
  ```

**With the venv active**, install dependencies (only needs to be done once,
or again after changing `requirements.txt`):
```
pip install -r requirements.txt
pip install jupyter notebook
```

Copy `.env.example` → `.env` and fill in real DB credentials, then:
```
uvicorn app.main:app --reload
```
Runs at `http://localhost:8000`.

To deactivate the venv when you're done:
```
deactivate
```

Trigger a full ingestion run (players + stats + opportunity + injuries):
```
curl -X POST http://localhost:8000/ingest/run
```
Trigger draft-prep data (season aggregates, draft capital, combine, ADP):
```
curl -X POST http://localhost:8000/ingest/draft-data
```
Optional — scope either to a single season:
```
curl -X POST "http://localhost:8000/ingest/run?season=2026"
```

### React client
```
cd C:\DraftApp\client
npm install
npm run dev
```
Runs at `http://localhost:3000`. Requires the ASP.NET API running on port 5080
(Vite's dev server proxies `/api/*` to it — see `vite.config.ts`).

### Jupyter (data exploration / model training)

With the venv active (see above):
```
cd C:\DraftApp\fantasy-ingestion
jupyter notebook
```
Opens at `http://localhost:8888`. If `jupyter` isn't recognized even with the
venv active, try `python -m notebook` instead — see Troubleshooting below.

Quick column-check snippet to run in a notebook cell before trusting the
ingestion pipeline's field mappings:
```python
import nflreadpy as nfl

print(nfl.load_player_stats([2025], summary_level="week").columns)
print(nfl.load_ff_playerids().columns)
print(nfl.load_schedules([2025]).columns)
print(nfl.load_ff_opportunity([2025], stat_type="weekly").columns)
print(nfl.load_injuries([2025]).columns)
print(nfl.load_seasonal_data([2025]).columns)
print(nfl.load_draft_picks().columns)
print(nfl.load_combine().columns)
print(nfl.load_ff_rankings().columns)
```

---

## Option B — Running the backend in Docker

This replaces the "install Python / install the ODBC driver / pip install /
dotnet restore" steps above with one command. React still runs natively (see
above) — containerizing it doesn't add much value in dev.

### First-time setup
```
cd C:\DraftApp
copy .env.example .env
```
Edit `.env` with your real SQL Server password.

### Start everything
```
docker compose up --build
```
- ASP.NET API → `http://localhost:5080`
- FastAPI ingestion → `http://localhost:8000`

Both containers reach your SQL Server (running natively on Windows, outside
Docker) via `host.docker.internal`.

### Trigger ingestion (same as before, just hitting the containerized service)
```
curl -X POST http://localhost:8000/ingest/run
curl -X POST http://localhost:8000/ingest/draft-data
```

### Everyday commands once set up
```
docker compose up -d        # start in background
docker compose logs -f      # tail logs from both services
docker compose down         # stop everything
docker compose up --build   # rebuild after changing code/dependencies
```

---

## SQL Server migrations

Run these in SSMS, in order, against your `FantasyFootball` database:
1. Your original schema (Players, WeeklyStats, MLModels, PlayerProjections, PlayerIdMap)
2. `migration_003_expanded_schema.sql` — Teams, Games, PlayerWeeklyStats (replaces WeeklyStats), PlayerWeeklyOpportunity, PlayerInjuries
3. `migration_004_draft_tables.sql` — PlayerSeasonStats, PlayerDraftProfile, PlayerCombineMetrics, PlayerADPSnapshot

---

## Quick troubleshooting

- **`npm`/`dotnet`/`python` not recognized** → the tool isn't installed, or you
  installed it with a terminal already open (PATH changes need a fresh terminal).

- **`jupyter` not recognized, even after `pip install jupyter`** → try
  `python -m notebook` instead, which bypasses the `jupyter` launcher's PATH
  lookup entirely. If that says "No module named notebook", run
  `python -m pip install notebook --upgrade` explicitly — the plain `jupyter`
  package is just a thin launcher and doesn't guarantee `notebook` installed
  alongside it.

- **`pip install` fails with `OSError: ... No such file or directory` and a
  hint about "Long Path support"** → hit on this machine, caused by
  jupyterlab's deeply nested files exceeding Windows' 260-character path
  limit (especially likely with Microsoft Store Python installs, which have
  very long AppData paths). Fixed here by using a project-local `.venv`
  instead (see the FastAPI ingestion setup above) — packages install under
  the short `C:\DraftApp\fantasy-ingestion\.venv\...` path instead of the
  Store's nested location. The permanent alternative is enabling Windows
  long paths system-wide (admin + restart required):
  ```
  New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name "LongPathsEnabled" -Value 1 -PropertyType DWORD -Force
  ```

- **`.venv\Scripts\activate` fails with "running scripts is disabled on this
  system" (PowerShell)** → PowerShell's default execution policy blocks local
  scripts. Either run `.venv\Scripts\activate.bat` from **Command Prompt**
  instead (works immediately, this is what worked on this machine), or fix it
  permanently in PowerShell with:
  ```
  Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
  ```

- **pyodbc connection errors** → confirm ODBC Driver 18 is installed (native)
  or check the container logs for the driver install step (Docker).

- **Ingestion returns 0 rows / lots of "skipped" log lines** → usually an ID
  crosswalk mismatch or a renamed nflreadpy column — run the column-check
  snippet in the Jupyter section above and compare against `transform.py`.
