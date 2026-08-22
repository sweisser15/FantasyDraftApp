import polars as pl
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db_models import PlayerIdMap

# nflverse's player-level sources (weekly/season stats, injuries, draft picks,
# combine) cover EVERY position, including offensive linemen and individual
# defensive players (IDP) — but Players only carries fantasy-relevant skill
# positions (see FANTASY_POSITIONS in players_sync.py). Without filtering,
# rows for e.g. an offensive lineman have no matching Players row and blow up
# on the FK constraint. Note: no 'DEF' here — that's Sleeper's team-defense
# entity, which never appears in nflverse's per-player data.
FANTASY_STAT_POSITIONS = {"QB", "RB", "WR", "TE", "K"}

# Map nflreadpy's column names -> our PlayerWeeklyStats column names.
# Verify these against `df.columns` from fetch_weekly_stats() before a real run —
# nflverse has renamed columns between versions before (e.g. recent_team vs team).
WEEKLY_STAT_COLUMN_MAP = {
    "completions": "Completions",
    "attempts": "Attempts",
    "passing_yards": "PassYards",
    "passing_tds": "PassTDs",
    "passing_interceptions": "Interceptions",
    "sacks_suffered": "Sacks",
    "sack_yards_lost": "SackYards",
    "sack_fumbles": "SackFumbles",
    "sack_fumbles_lost": "SackFumblesLost",
    "passing_air_yards": "PassingAirYards",
    "passing_yards_after_catch": "PassingYardsAfterCatch",
    "passing_first_downs": "PassingFirstDowns",
    "passing_epa": "PassingEpa",
    "carries": "Carries",
    "rushing_yards": "RushYards",
    "rushing_tds": "RushTDs",
    "rushing_fumbles": "RushingFumbles",
    "rushing_fumbles_lost": "RushingFumblesLost",
    "rushing_first_downs": "RushingFirstDowns",
    "rushing_epa": "RushingEpa",
    "targets": "Targets",
    "receptions": "Receptions",
    "receiving_yards": "RecYards",
    "receiving_tds": "RecTDs",
    "receiving_fumbles": "ReceivingFumbles",
    "receiving_fumbles_lost": "ReceivingFumblesLost",
    "receiving_air_yards": "ReceivingAirYards",
    "receiving_yards_after_catch": "ReceivingYardsAfterCatch",
    "receiving_first_downs": "ReceivingFirstDowns",
    "receiving_epa": "ReceivingEpa",
    "fantasy_points": "FantasyPoints",
    "fantasy_points_ppr": "FantasyPointsPPR",
    "target_share": "TargetShare",
    "air_yards_share": "AirYardsShare",
    "wopr": "Wopr",
    "racr": "Racr",
}

# Corrected against real load_ff_opportunity() output — this is NOT share/WOPR
# data (that turned out to live in load_player_stats() instead, see
# WEEKLY_STAT_COLUMN_MAP above). This is actual-vs-expected fantasy output,
# broken down by pass/rec/rush, with a _diff column for each. The diff columns
# are a direct measure of TD/scoring luck — a well-known regression-to-mean
# signal (heavy positive diff = due for regression, heavy negative = buy-low).
OPPORTUNITY_COLUMN_MAP = {
    "pass_fantasy_points": "PassFantasyPoints",
    "pass_fantasy_points_exp": "PassFantasyPointsExpected",
    "pass_fantasy_points_diff": "PassFantasyPointsDiff",
    "rec_fantasy_points": "RecFantasyPoints",
    "rec_fantasy_points_exp": "RecFantasyPointsExpected",
    "rec_fantasy_points_diff": "RecFantasyPointsDiff",
    "rush_fantasy_points": "RushFantasyPoints",
    "rush_fantasy_points_exp": "RushFantasyPointsExpected",
    "rush_fantasy_points_diff": "RushFantasyPointsDiff",
    "total_fantasy_points": "TotalFantasyPoints",
    "total_fantasy_points_exp": "TotalFantasyPointsExpected",
    "total_fantasy_points_diff": "TotalFantasyPointsDiff",
    "total_touchdown": "TotalTouchdowns",
    "total_touchdown_exp": "TotalTouchdownsExpected",
    "total_touchdown_diff": "TotalTouchdownsDiff",
    "total_yards_gained": "TotalYardsGained",
    "total_yards_gained_exp": "TotalYardsGainedExpected",
    "total_yards_gained_diff": "TotalYardsGainedDiff",
}


def _load_gsis_to_sleeper(session: Session) -> dict:
    return {
        row.GsisId: row.SleeperId
        for row in session.scalars(select(PlayerIdMap))
        if row.SleeperId is not None
    }


def transform_weekly_stats(raw: pl.DataFrame, session: Session) -> tuple[list[dict], list[dict]]:
    """
    Translates nflreadpy's weekly stats (keyed by gsis_id) onto Sleeper's PlayerId,
    ready for upsert into PlayerWeeklyStats. Rows with no known Sleeper mapping
    are dropped rather than inserted with a null PlayerId (PlayerId is a FK).

    Returns (rows, player_stubs) — player_stubs is passed to
    ensure_players_exist() before inserting, since some Sleeper IDs the
    crosswalk resolves correctly aren't yet in Players (see that function's
    docstring for why).
    """
    gsis_to_sleeper = _load_gsis_to_sleeper(session)
    rows: list[dict] = []
    stubs: list[dict] = []
    skipped = 0

    for record in raw.iter_rows(named=True):
        if record.get("position") not in FANTASY_STAT_POSITIONS:
            continue

        gsis_id = record.get("player_id")
        sleeper_id = gsis_to_sleeper.get(gsis_id)
        if sleeper_id is None:
            skipped += 1
            continue

        row = {
            "PlayerId": sleeper_id,
            "Season": record["season"],
            "Week": record["week"],
            "Team": record.get("team") or record.get("recent_team"),
            "Opponent": record.get("opponent_team"),
        }
        for source_col, dest_col in WEEKLY_STAT_COLUMN_MAP.items():
            row[dest_col] = record.get(source_col)

        rows.append(row)
        stubs.append({
            "PlayerId": sleeper_id,
            "FullName": record.get("player_display_name") or record.get("player_name"),
            "Position": record.get("position"),
            "Team": record.get("team") or record.get("recent_team"),
        })

    if skipped:
        print(f"[transform] weekly_stats: skipped {skipped} rows with no Sleeper ID mapping")

    return rows, stubs


def transform_opportunity(raw: pl.DataFrame, session: Session) -> tuple[list[dict], list[dict]]:
    """
    Translates nflreadpy's ff_opportunity data onto Sleeper's PlayerId,
    ready for upsert into PlayerWeeklyOpportunity. Returns (rows, player_stubs)
    — see transform_weekly_stats for why stubs are needed.
    """
    gsis_to_sleeper = _load_gsis_to_sleeper(session)
    rows: list[dict] = []
    stubs: list[dict] = []
    skipped = 0

    for record in raw.iter_rows(named=True):
        if record.get("position") not in FANTASY_STAT_POSITIONS:
            continue

        gsis_id = record.get("player_id")
        sleeper_id = gsis_to_sleeper.get(gsis_id)
        if sleeper_id is None:
            skipped += 1
            continue

        row = {
            "PlayerId": sleeper_id,
            "Season": record["season"],
            "Week": record["week"],
        }
        for source_col, dest_col in OPPORTUNITY_COLUMN_MAP.items():
            row[dest_col] = record.get(source_col)

        rows.append(row)
        stubs.append({
            "PlayerId": sleeper_id,
            "FullName": record.get("full_name"),
            "Position": record.get("position"),
            "Team": record.get("posteam"),
        })

    if skipped:
        print(f"[transform] opportunity: skipped {skipped} rows with no Sleeper ID mapping")

    return rows, stubs


def transform_injuries(raw: pl.DataFrame, session: Session) -> tuple[list[dict], list[dict]]:
    """Translates nflreadpy's injury report data onto Sleeper's PlayerId. Returns (rows, player_stubs)."""
    gsis_to_sleeper = _load_gsis_to_sleeper(session)
    rows: list[dict] = []
    stubs: list[dict] = []
    skipped = 0

    for record in raw.iter_rows(named=True):
        if record.get("position") not in FANTASY_STAT_POSITIONS:
            continue

        gsis_id = record.get("gsis_id")
        sleeper_id = gsis_to_sleeper.get(gsis_id)
        if sleeper_id is None:
            skipped += 1
            continue

        rows.append({
            "PlayerId": sleeper_id,
            "Season": record["season"],
            "Week": record["week"],
            "ReportStatus": record.get("report_status"),
            "PracticeStatus": record.get("practice_status"),
            "InjuryBodyPart": record.get("report_primary_injury"),
        })
        stubs.append({
            "PlayerId": sleeper_id,
            "FullName": record.get("full_name"),
            "Position": record.get("position"),
            "Team": record.get("team"),
        })

    if skipped:
        print(f"[transform] injuries: skipped {skipped} rows with no Sleeper ID mapping")

    return rows, stubs


def transform_games(raw: pl.DataFrame) -> list[dict]:
    """
    Maps nflreadpy's schedule data onto the Games table. No player ID
    translation needed here — this is team/game-level data.
    """
    rows: list[dict] = []
    for record in raw.iter_rows(named=True):
        rows.append({
            "GameId": record["game_id"],
            "Season": record["season"],
            "Week": record["week"],
            "GameDate": record.get("gameday"),
            "HomeTeam": record["home_team"],
            "AwayTeam": record["away_team"],
            "HomeScore": record.get("home_score"),
            "AwayScore": record.get("away_score"),
            "Roof": record.get("roof"),
            "Surface": record.get("surface"),
            "SpreadLine": record.get("spread_line"),
            "TotalLine": record.get("total_line"),
        })
    return rows


SEASON_STAT_COLUMN_MAP = {
    "games": "GamesPlayed",
    "completions": "Completions",
    "attempts": "Attempts",
    "passing_yards": "PassYards",
    "passing_tds": "PassTDs",
    "passing_interceptions": "Interceptions",
    "passing_epa": "PassingEpaTotal",
    "carries": "Carries",
    "rushing_yards": "RushYards",
    "rushing_tds": "RushTDs",
    "rushing_epa": "RushingEpaTotal",
    "targets": "Targets",
    "receptions": "Receptions",
    "receiving_yards": "RecYards",
    "receiving_tds": "RecTDs",
    "receiving_epa": "ReceivingEpaTotal",
    "fantasy_points": "FantasyPoints",
    "fantasy_points_ppr": "FantasyPointsPPR",
}


def transform_season_stats(raw: pl.DataFrame, session: Session) -> tuple[list[dict], list[dict]]:
    """Translates nflreadpy's seasonal stats onto Sleeper's PlayerId. Returns (rows, player_stubs)."""
    gsis_to_sleeper = _load_gsis_to_sleeper(session)
    rows: list[dict] = []
    stubs: list[dict] = []
    skipped = 0

    for record in raw.iter_rows(named=True):
        if record.get("position") not in FANTASY_STAT_POSITIONS:
            continue

        gsis_id = record.get("player_id")
        sleeper_id = gsis_to_sleeper.get(gsis_id)
        if sleeper_id is None:
            skipped += 1
            continue

        row = {"PlayerId": sleeper_id, "Season": record["season"]}
        for source_col, dest_col in SEASON_STAT_COLUMN_MAP.items():
            row[dest_col] = record.get(source_col)
        rows.append(row)
        stubs.append({
            "PlayerId": sleeper_id,
            "FullName": record.get("player_display_name") or record.get("player_name"),
            "Position": record.get("position"),
            "Team": record.get("team") or record.get("recent_team"),
        })

    if skipped:
        print(f"[transform] season_stats: skipped {skipped} rows with no Sleeper ID mapping")

    return rows, stubs


def transform_draft_profile(raw: pl.DataFrame, session: Session) -> tuple[list[dict], list[dict]]:
    """
    Translates nflreadpy's draft picks data onto Sleeper's PlayerId.
    Draft picks data generally carries gsis_id directly, so this uses
    the same crosswalk as everything else — verify this holds when you
    check columns (some very old draft classes may lack gsis_id).
    Returns (rows, player_stubs).
    """
    gsis_to_sleeper = _load_gsis_to_sleeper(session)
    rows: list[dict] = []
    stubs: list[dict] = []
    skipped = 0

    for record in raw.iter_rows(named=True):
        if record.get("position") not in FANTASY_STAT_POSITIONS:
            continue

        gsis_id = record.get("gsis_id")
        sleeper_id = gsis_to_sleeper.get(gsis_id)
        if sleeper_id is None:
            skipped += 1
            continue

        rows.append({
            "PlayerId": sleeper_id,
            "DraftYear": record.get("season"),
            "DraftRound": record.get("round"),
            "DraftPickOverall": record.get("pick"),
            "DraftedByTeam": record.get("team"),
            "College": record.get("college"),
        })
        stubs.append({
            "PlayerId": sleeper_id,
            "FullName": record.get("pfr_player_name"),
            "Position": record.get("position"),
            "Team": None,  # draft_picks' "team" column is a full name ("Pittsburgh
                           # Steelers"), not the short code ("PIT") Players.Team
                           # expects elsewhere — and it's the drafting team, not
                           # necessarily current team, so not worth mapping anyway.
        })

    if skipped:
        print(f"[transform] draft_profile: skipped {skipped} rows with no Sleeper ID mapping")

    return rows, stubs


def _load_pfr_to_sleeper(session: Session) -> dict:
    return {
        row.PfrId: row.SleeperId
        for row in session.scalars(select(PlayerIdMap))
        if row.SleeperId is not None and row.PfrId is not None
    }


def _load_fantasypros_to_sleeper(session: Session) -> dict:
    return {
        row.FantasyProsId: row.SleeperId
        for row in session.scalars(select(PlayerIdMap))
        if row.SleeperId is not None and row.FantasyProsId is not None
    }


def _parse_feet_inches_height(value) -> float | None:
    """
    Combine's "ht" field turns out to be a string like "6-4" (feet-inches),
    confirmed via a real truncation error — not a raw number of inches like
    originally assumed. Converts "6-4" -> 76.0 total inches. Returns None for
    anything that doesn't match the expected pattern rather than raising, so
    one weird row doesn't blow up the whole batch.
    """
    if value is None:
        return None
    try:
        feet_str, inches_str = str(value).split("-")
        return float(feet_str) * 12 + float(inches_str)
    except (ValueError, AttributeError):
        return None


def transform_combine(raw: pl.DataFrame, session: Session) -> tuple[list[dict], list[dict]]:
    """
    Translates nflreadpy's combine data onto Sleeper's PlayerId.

    CONFIRMED: combine data has no gsis_id at all, only pfr_id — the original
    caveat about this join was correct. Fixed by joining through PfrId in the
    (now widened) PlayerIdMap instead of GsisId. Returns (rows, player_stubs).
    """
    pfr_to_sleeper = _load_pfr_to_sleeper(session)
    rows: list[dict] = []
    stubs: list[dict] = []
    skipped = 0

    for record in raw.iter_rows(named=True):
        if record.get("pos") not in FANTASY_STAT_POSITIONS:
            continue

        pfr_id = record.get("pfr_id")
        sleeper_id = pfr_to_sleeper.get(pfr_id)
        if sleeper_id is None:
            skipped += 1
            continue

        rows.append({
            "PlayerId": sleeper_id,
            "HeightInches": _parse_feet_inches_height(record.get("ht")),
            "WeightLbs": record.get("wt"),
            "FortyYardDash": record.get("forty"),
            "VerticalJumpInches": record.get("vertical"),
            "BenchPressReps": record.get("bench"),
            "BroadJumpInches": record.get("broad_jump"),
            "ThreeConeSeconds": record.get("cone"),
            "ShuttleSeconds": record.get("shuttle"),
        })
        stubs.append({
            "PlayerId": sleeper_id,
            "FullName": record.get("player_name"),
            "Position": record.get("pos"),
            "Team": None,  # CONFIRMED via diagnose.py: same issue as draft_picks —
                           # combine's "draft_team" is a full franchise name
                           # ("Pittsburgh Steelers"), not the short code Players.Team
                           # expects. This was the actual source of the persistent
                           # truncation error — draft_profile's fix was correct all
                           # along; this sibling function had the identical bug.
        })

    if skipped:
        print(f"[transform] combine: skipped {skipped} rows with no PFR->Sleeper ID mapping")

    return rows, stubs


def transform_adp(raw: pl.DataFrame, session: Session, season: int, scoring_format: str, snapshot_date) -> tuple[list[dict], list[dict]]:
    """
    Translates nflreadpy's fantasy rankings data onto Sleeper's PlayerId.

    CORRECTED from the original design: load_ff_rankings() carries no
    gsis_id/sleeper_id/adp at all. The real join key is "id" (FantasyPros'
    own player id), matched against PlayerIdMap.FantasyProsId. There's also
    no literal ADP figure — "ecr" (Expert Consensus Rank) is the closest
    market-value signal available from this source, alongside "best"/"worst"
    (the range of individual expert ranks) and "player_owned_avg" (rostership
    %, a reasonable ADP proxy). ADP and PositionRank stay unpopulated (null)
    from this source; a future Sleeper-draft-based source could fill those in.

    Uses the source's own "scrape_date" as the snapshot date when present,
    since that's more accurate than "whenever this job happened to run."
    Returns (rows, player_stubs) — same pattern as every other player-keyed
    transform, since some ranked players turned out to not yet be in Players.
    """
    fp_to_sleeper = _load_fantasypros_to_sleeper(session)
    rows: list[dict] = []
    stubs: list[dict] = []
    skipped = 0

    for record in raw.iter_rows(named=True):
        fantasypros_id = record.get("id")
        sleeper_id = fp_to_sleeper.get(str(fantasypros_id)) if fantasypros_id is not None else None
        if sleeper_id is None:
            skipped += 1
            continue

        rows.append({
            "PlayerId": sleeper_id,
            "Season": season,
            "ScoringFormat": scoring_format,
            "SnapshotDate": record.get("scrape_date") or snapshot_date,
            "ADP": None,  # not available from this source — see docstring
            "PositionRank": None,  # not available from this source — see docstring
            "ExpertConsensusRank": record.get("ecr"),
            "BestRank": record.get("best"),
            "WorstRank": record.get("worst"),
            "OwnershipPct": record.get("player_owned_avg"),
        })
        stubs.append({
            "PlayerId": sleeper_id,
            "FullName": record.get("player"),
            "Position": record.get("pos"),
            "Team": record.get("team"),
        })

    if skipped:
        print(f"[transform] adp: skipped {skipped} rows with no FantasyPros->Sleeper ID mapping")

    return rows, stubs


# Team stats share the same underlying column set as player weekly/season
# stats (hypothesis — verify against real load_team_stats() output). Reusing
# the naming pattern rather than re-declaring it, since it's the same source
# data just aggregated by team.
TEAM_STAT_COLUMN_MAP = {
    "completions": "Completions",
    "attempts": "Attempts",
    "passing_yards": "PassYards",
    "passing_tds": "PassTDs",
    "passing_interceptions": "Interceptions",
    "sacks_suffered": "Sacks",
    "sack_yards_lost": "SackYards",
    "passing_epa": "PassingEpa",
    "carries": "Carries",
    "rushing_yards": "RushYards",
    "rushing_tds": "RushTDs",
    "rushing_epa": "RushingEpa",
    "targets": "Targets",
    "receptions": "Receptions",
    "receiving_yards": "RecYards",
    "receiving_tds": "RecTDs",
    "receiving_epa": "ReceivingEpa",
    "def_sacks": "DefSacks",
    "def_interceptions": "DefInterceptions",
    "def_tds": "DefTDs",
    "def_fumbles_forced": "DefFumblesForced",
    "fg_made": "FieldGoalsMade",
    "fg_att": "FieldGoalsAttempted",
    "pat_made": "ExtraPointsMade",
    "fantasy_points": "FantasyPoints",
    "fantasy_points_ppr": "FantasyPointsPPR",
}

TEAM_SEASON_STAT_COLUMN_MAP = {
    "games": "GamesPlayed",
    "completions": "Completions",
    "attempts": "Attempts",
    "passing_yards": "PassYards",
    "passing_tds": "PassTDs",
    "passing_interceptions": "Interceptions",
    "passing_epa": "PassingEpaTotal",
    "carries": "Carries",
    "rushing_yards": "RushYards",
    "rushing_tds": "RushTDs",
    "rushing_epa": "RushingEpaTotal",
    "targets": "Targets",
    "receptions": "Receptions",
    "receiving_yards": "RecYards",
    "receiving_tds": "RecTDs",
    "receiving_epa": "ReceivingEpaTotal",
    "def_sacks": "DefSacks",
    "def_interceptions": "DefInterceptions",
    "def_tds": "DefTDs",
    "fantasy_points": "FantasyPoints",
    "fantasy_points_ppr": "FantasyPointsPPR",
}


def transform_team_weekly_stats(raw: pl.DataFrame) -> list[dict]:
    """
    Maps nflreadpy's team weekly stats onto TeamWeeklyStats. No ID crosswalk
    needed — team codes are already consistent across Teams/Games/Players
    (e.g. 'KC', 'BUF'), unlike player-level data.
    """
    rows: list[dict] = []
    for record in raw.iter_rows(named=True):
        row = {
            "Team": record.get("team") or record.get("recent_team"),
            "Season": record["season"],
            "Week": record["week"],
            "GameId": record.get("game_id"),
            "Opponent": record.get("opponent_team"),
        }
        for source_col, dest_col in TEAM_STAT_COLUMN_MAP.items():
            row[dest_col] = record.get(source_col)
        rows.append(row)
    return rows


def transform_team_season_stats(raw: pl.DataFrame) -> list[dict]:
    """Maps nflreadpy's team season stats onto TeamSeasonStats."""
    rows: list[dict] = []
    for record in raw.iter_rows(named=True):
        row = {
            "Team": record.get("team") or record.get("recent_team"),
            "Season": record["season"],
        }
        for source_col, dest_col in TEAM_SEASON_STAT_COLUMN_MAP.items():
            row[dest_col] = record.get(source_col)
        rows.append(row)
    return rows
