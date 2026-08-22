import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.config import settings
from app.database import SessionLocal
from app.ingestion.pipeline import run_full_ingestion

logger = logging.getLogger("scheduler")

scheduler = BackgroundScheduler()


def _scheduled_ingestion_job():
    session = SessionLocal()
    try:
        result = run_full_ingestion(settings.seasons, session)
        logger.info("Scheduled ingestion complete: %s", result)
    except Exception:
        logger.exception("Scheduled ingestion failed")
    finally:
        session.close()


def start_scheduler():
    """
    Runs ingestion nightly at 4am server time — after Monday/Thursday/Sunday
    night games have finished and stats have settled upstream in nflverse.
    Adjust the cron trigger as you like (e.g. only run day-after-games during season).
    """
    if not settings.enable_scheduler:
        return

    scheduler.add_job(_scheduled_ingestion_job, "cron", hour=4, minute=0, id="nightly_ingestion")
    scheduler.start()
    logger.info("Ingestion scheduler started — nightly run at 04:00")
