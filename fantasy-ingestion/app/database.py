from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app.config import settings

# NOTE: fast_executemany is intentionally OFF. It was on originally for bulk-
# insert performance, but it infers per-column string buffer sizes from just
# the FIRST batch of rows — if a later row has a longer string than that
# initial guess, pyodbc throws "String data, right truncation" and the whole
# batch fails. At this data volume (thousands of rows, not millions), the
# performance cost of leaving it off is negligible compared to the certainty
# of it actually working.
engine = create_engine(settings.sqlalchemy_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_session() -> Session:
    """FastAPI dependency — yields a SQLAlchemy session and closes it after the request."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
