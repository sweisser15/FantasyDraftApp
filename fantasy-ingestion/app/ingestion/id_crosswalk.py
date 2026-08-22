import polars as pl
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db_models import PlayerIdMap
from app.ingestion.nflverse_client import fetch_id_crosswalk

# Confirmed against real load_ff_playerids() output. Widened from the original
# gsis_id/sleeper_id/name-only version after discovering combine data (keyed by
# pfr_id) and ff_rankings data (keyed by FantasyPros' own "id") don't carry
# gsis_id at all — so gsis_id alone wasn't enough to join everything.
CROSSWALK_COLUMNS = ["gsis_id", "sleeper_id", "pfr_id", "fantasypros_id", "yahoo_id", "cbs_id", "name"]


def sync_id_crosswalk(session: Session) -> int:
    """
    Refreshes the PlayerIdMap table from nflverse's ID mapping data.
    Run this before syncing weekly stats, and periodically thereafter
    (new players enter the mapping as rookies get drafted etc).

    Returns the number of rows upserted.
    """
    df = fetch_id_crosswalk()
    df = df.select(CROSSWALK_COLUMNS).drop_nulls(subset=["gsis_id"])

    existing = {row.GsisId: row for row in session.scalars(select(PlayerIdMap))}

    upserted = 0
    for row in df.iter_rows(named=True):
        gsis_id = row["gsis_id"]

        if gsis_id in existing:
            record = existing[gsis_id]
        else:
            record = PlayerIdMap(GsisId=gsis_id)
            session.add(record)
            # BUG FIX: register the new record in `existing` immediately, not
            # just rows that were already in the DB before this loop started.
            # The source data (DynastyProcess ID mapping) contains duplicate
            # rows for the same gsis_id — without this, two duplicate rows in
            # the same batch would both try to INSERT the same primary key
            # instead of the second one updating the first, causing a
            # PRIMARY KEY violation on commit.
            existing[gsis_id] = record

        record.SleeperId = row.get("sleeper_id")
        record.PfrId = row.get("pfr_id")
        record.FantasyProsId = row.get("fantasypros_id")
        record.YahooId = row.get("yahoo_id")
        record.CbsId = row.get("cbs_id")
        record.FullName = row.get("name")

        upserted += 1

    session.commit()
    return upserted
