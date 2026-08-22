import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_session
from app.ingestion.pipeline import run_full_ingestion, run_draft_data_ingestion
from app.scheduler import start_scheduler

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield


app = FastAPI(title="Fantasy Football Ingestion Service", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest/run")
async def trigger_ingestion(
    season: int | None = None,
    session: Session = Depends(get_session),
):
    """
    Manually trigger a full ingestion run.
    - No `season` param: runs across all configured BACKFILL_SEASONS (use for first-time setup).
    - `season=2026`: runs for just that season (use for a quick in-season refresh).

    Runs in a threadpool since nflreadpy + pandas/polars calls are blocking.
    """
    seasons = [season] if season else settings.seasons

    try:
        result = await run_in_threadpool(run_full_ingestion, seasons, session)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    return result


@app.post("/ingest/draft-data")
async def trigger_draft_data_ingestion(
    season: int | None = None,
    session: Session = Depends(get_session),
):
    """
    Manually trigger the draft-prep data pipeline: season aggregates, draft
    capital, combine metrics, and a fresh ADP snapshot. Run `/ingest/run` at
    least once first (this depends on Players + PlayerIdMap already being
    populated).
    """
    seasons = [season] if season else settings.seasons

    try:
        result = await run_in_threadpool(run_draft_data_ingestion, seasons, session)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Draft data ingestion failed: {exc}") from exc

    return result
