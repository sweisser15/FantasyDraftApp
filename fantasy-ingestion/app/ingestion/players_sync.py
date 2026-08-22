from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db_models import Player
from app.ingestion.sleeper_client import fetch_sleeper_players

FANTASY_POSITIONS = {"QB", "RB", "WR", "TE", "K", "DEF"}


def sync_players(session: Session) -> dict:
    """
    Upserts the Players table from Sleeper's player pool, filtered down to
    skill positions relevant to fantasy. Run this before syncing weekly stats,
    since WeeklyStats.PlayerId is a foreign key into Players.
    """
    raw_players = fetch_sleeper_players()

    existing = {p.PlayerId: p for p in session.scalars(select(Player))}
    inserted = 0
    updated = 0

    for sleeper_id, data in raw_players.items():
        position = data.get("position")
        if position not in FANTASY_POSITIONS:
            continue

        full_name = data.get("full_name") or f"{data.get('first_name', '')} {data.get('last_name', '')}".strip()
        if not full_name:
            continue

        if sleeper_id in existing:
            record = existing[sleeper_id]
            record.FullName = full_name
            record.Position = position
            record.Team = data.get("team")
            record.Status = data.get("status")
            updated += 1
        else:
            session.add(Player(
                PlayerId=sleeper_id,
                FullName=full_name,
                Position=position,
                Team=data.get("team"),
                Status=data.get("status"),
            ))
            inserted += 1

    session.commit()
    return {"inserted": inserted, "updated": updated}


def ensure_players_exist(stub_rows: list[dict], session: Session) -> int:
    """
    Safety net for the same reason ensure_teams_exist exists for Teams:
    nflverse's per-player sources sometimes reference a Sleeper ID (resolved
    correctly via the crosswalk) that isn't actually in Players — usually
    because sync_players's Sleeper-side data was missing a name, or Sleeper's
    own position label didn't match nflverse's for that player at sync time.

    Rather than dropping these rows (losing real stats), auto-create a
    minimal Player row using whatever name/position/team is available in the
    same source record. stub_rows: list of dicts with PlayerId, FullName,
    Position, Team keys — duplicates across the batch are fine, only the
    first occurrence of each PlayerId is used.

    Call this BEFORE inserting any table with a PlayerId FK, right after
    building that table's rows.
    """
    existing_ids = {p.PlayerId for p in session.scalars(select(Player))}
    seen_this_batch: set[str] = set()
    created = 0

    for stub in stub_rows:
        player_id = stub["PlayerId"]
        if player_id in existing_ids or player_id in seen_this_batch:
            continue

        session.add(Player(
            PlayerId=player_id,
            FullName=stub.get("FullName") or f"Unknown ({player_id})",
            Position=stub.get("Position") or "UNK",
            Team=stub.get("Team"),
            Status=None,
        ))
        seen_this_batch.add(player_id)
        created += 1

    if created:
        session.commit()

    return created
