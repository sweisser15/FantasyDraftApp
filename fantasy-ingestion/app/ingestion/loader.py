from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db_models import (
    PlayerWeeklyStat, PlayerWeeklyOpportunity, PlayerInjury, Game,
    PlayerSeasonStat, PlayerDraftProfile, PlayerCombineMetrics, PlayerADPSnapshot,
    TeamWeeklyStat, TeamSeasonStat,
)


def _upsert(rows: list[dict], model, key_fields: tuple[str, ...], session: Session) -> dict:
    """
    Generic read-then-write upsert keyed on the given fields.
    Fine for nightly batch volumes (a few thousand rows/week). If this needs
    to scale up significantly, swap for a SQL Server MERGE statement instead.
    """
    inserted = 0
    updated = 0

    # BUG FIX: the session uses autoflush=False (see database.py), so a row
    # added earlier in this same batch — still pending, not yet flushed to
    # the DB — would NOT be found by a fresh SELECT for a duplicate key later
    # in the same batch. Source data sometimes contains duplicate rows for
    # the same key (seen in PlayerIdMap's source data). This in-memory cache
    # tracks rows already seen/created in THIS batch so duplicates update the
    # same object instead of both trying to INSERT and violating the PK.
    seen: dict[tuple, object] = {}

    for row in rows:
        key = tuple(row[field] for field in key_fields)

        if key in seen:
            existing = seen[key]
        else:
            filters = [getattr(model, field) == row[field] for field in key_fields]
            existing = session.scalar(select(model).where(*filters))

        if existing:
            for key_name, value in row.items():
                setattr(existing, key_name, value)
            updated += 1
        else:
            existing = model(**row)
            session.add(existing)
            inserted += 1

        seen[key] = existing

    session.commit()
    return {"inserted": inserted, "updated": updated}


def upsert_weekly_stats(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, PlayerWeeklyStat, ("PlayerId", "Season", "Week"), session)


def upsert_opportunity(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, PlayerWeeklyOpportunity, ("PlayerId", "Season", "Week"), session)


def upsert_injuries(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, PlayerInjury, ("PlayerId", "Season", "Week"), session)


def upsert_games(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, Game, ("GameId",), session)


def upsert_season_stats(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, PlayerSeasonStat, ("PlayerId", "Season"), session)


def upsert_draft_profile(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, PlayerDraftProfile, ("PlayerId",), session)


def upsert_combine(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, PlayerCombineMetrics, ("PlayerId",), session)


def upsert_adp(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, PlayerADPSnapshot, ("PlayerId", "Season", "ScoringFormat", "SnapshotDate"), session)


def upsert_team_weekly_stats(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, TeamWeeklyStat, ("Team", "Season", "Week"), session)


def upsert_team_season_stats(rows: list[dict], session: Session) -> dict:
    return _upsert(rows, TeamSeasonStat, ("Team", "Season"), session)
