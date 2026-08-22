from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db_models import Team

# Static seed data — the 32 NFL teams change essentially never (the last
# relocation/rename was the Raiders' 2020 move to Las Vegas), so this is
# more reliable than depending on nflreadpy exposing a dedicated teams
# endpoint with a stable schema. Update this list manually in the rare
# event of a team relocation or rebrand.
NFL_TEAMS = [
    ("ARI", "Arizona Cardinals", "NFC", "West"),
    ("ATL", "Atlanta Falcons", "NFC", "South"),
    ("BAL", "Baltimore Ravens", "AFC", "North"),
    ("BUF", "Buffalo Bills", "AFC", "East"),
    ("CAR", "Carolina Panthers", "NFC", "South"),
    ("CHI", "Chicago Bears", "NFC", "North"),
    ("CIN", "Cincinnati Bengals", "AFC", "North"),
    ("CLE", "Cleveland Browns", "AFC", "North"),
    ("DAL", "Dallas Cowboys", "NFC", "East"),
    ("DEN", "Denver Broncos", "AFC", "West"),
    ("DET", "Detroit Lions", "NFC", "North"),
    ("GB", "Green Bay Packers", "NFC", "North"),
    ("HOU", "Houston Texans", "AFC", "South"),
    ("IND", "Indianapolis Colts", "AFC", "South"),
    ("JAX", "Jacksonville Jaguars", "AFC", "South"),
    ("KC", "Kansas City Chiefs", "AFC", "West"),
    ("LAC", "Los Angeles Chargers", "AFC", "West"),
    ("LAR", "Los Angeles Rams", "NFC", "West"),
    ("LV", "Las Vegas Raiders", "AFC", "West"),
    ("MIA", "Miami Dolphins", "AFC", "East"),
    ("MIN", "Minnesota Vikings", "NFC", "North"),
    ("NE", "New England Patriots", "AFC", "East"),
    ("NO", "New Orleans Saints", "NFC", "South"),
    ("NYG", "New York Giants", "NFC", "East"),
    ("NYJ", "New York Jets", "AFC", "East"),
    ("PHI", "Philadelphia Eagles", "NFC", "East"),
    ("PIT", "Pittsburgh Steelers", "AFC", "North"),
    ("SEA", "Seattle Seahawks", "NFC", "West"),
    ("SF", "San Francisco 49ers", "NFC", "West"),
    ("TB", "Tampa Bay Buccaneers", "NFC", "South"),
    ("TEN", "Tennessee Titans", "AFC", "South"),
    ("WAS", "Washington Commanders", "NFC", "East"),
]


def sync_teams(session: Session) -> dict:
    """Seeds/refreshes the Teams table. Cheap — run this every ingestion pass."""
    existing = {t.TeamCode: t for t in session.scalars(select(Team))}
    inserted = 0
    updated = 0

    for code, name, conference, division in NFL_TEAMS:
        if code in existing:
            record = existing[code]
            record.TeamName = name
            record.Conference = conference
            record.Division = division
            updated += 1
        else:
            session.add(Team(TeamCode=code, TeamName=name, Conference=conference, Division=division))
            inserted += 1

    session.commit()
    return {"inserted": inserted, "updated": updated}


def ensure_teams_exist(team_codes: set[str], session: Session) -> int:
    """
    Safety net for team-code mismatches: nflverse hasn't always been fully
    consistent about team abbreviations across its data sources (e.g. 'LA'
    vs 'LAR' for the Rams have both shown up in different nflverse tables
    historically). Rather than trying to hand-maintain every alias in
    NFL_TEAMS, this auto-creates a minimal placeholder row for any team code
    referenced by incoming data (Games, weekly stats, etc.) that isn't
    already in the Teams table — preventing FK violations without needing
    to guess every possible naming variant up front.

    Call this BEFORE inserting any table with a Team/HomeTeam/AwayTeam FK.
    Placeholder rows have TeamName set to the code itself; if you spot one
    in the data later, add a proper alias to NFL_TEAMS above instead.
    """
    team_codes = {code for code in team_codes if code}  # drop None/empty
    existing_codes = {t.TeamCode for t in session.scalars(select(Team))}
    missing = team_codes - existing_codes

    for code in missing:
        session.add(Team(TeamCode=code, TeamName=code, Conference=None, Division=None))

    if missing:
        session.commit()

    return len(missing)
