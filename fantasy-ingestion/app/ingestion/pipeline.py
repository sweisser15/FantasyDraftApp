from datetime import date, datetime

from sqlalchemy.orm import Session

from app.ingestion.teams_sync import sync_teams, ensure_teams_exist
from app.ingestion.players_sync import sync_players, ensure_players_exist
from app.ingestion.id_crosswalk import sync_id_crosswalk
from app.ingestion.nflverse_client import (
    fetch_weekly_stats,
    fetch_schedules,
    fetch_opportunity,
    fetch_injuries,
    fetch_seasonal_stats,
    fetch_draft_picks,
    fetch_combine,
    fetch_ff_rankings,
    fetch_team_weekly_stats,
    fetch_team_season_stats,
)
from app.ingestion.transform import (
    transform_weekly_stats,
    transform_opportunity,
    transform_injuries,
    transform_games,
    transform_season_stats,
    transform_draft_profile,
    transform_combine,
    transform_adp,
    transform_team_weekly_stats,
    transform_team_season_stats,
)
from app.ingestion.loader import (
    upsert_weekly_stats,
    upsert_opportunity,
    upsert_injuries,
    upsert_games,
    upsert_season_stats,
    upsert_draft_profile,
    upsert_combine,
    upsert_adp,
    upsert_team_weekly_stats,
    upsert_team_season_stats,
)


def run_full_ingestion(seasons: list[int], session: Session) -> dict:
    """
    End-to-end ingestion run, in dependency order:
      1. Teams        — static seed, cheap, run every time
      2. Players      — from Sleeper (canonical fantasy-relevant player list)
      3. ID crosswalk — GSIS <-> Sleeper mapping, needed before any nflverse join
      4. Games        — schedule/matchup context (no player ID translation needed)
      5. Weekly stats — the core counting + efficiency stats
      6. Opportunity  — usage-based expected fantasy points (target share, WOPR, etc.)
      7. Injuries     — weekly injury report designations
      8. Team weekly stats — team-level aggregates (matchup-strength features)
    """
    teams_result = sync_teams(session)
    players_result = sync_players(session)
    crosswalk_count = sync_id_crosswalk(session)

    games_raw = fetch_schedules(seasons)
    games_rows = transform_games(games_raw)
    games_team_codes = {row["HomeTeam"] for row in games_rows} | {row["AwayTeam"] for row in games_rows}
    ensure_teams_exist(games_team_codes, session)
    games_result = upsert_games(games_rows, session)

    stats_raw = fetch_weekly_stats(seasons)
    stats_rows, stats_player_stubs = transform_weekly_stats(stats_raw, session)
    stats_team_codes = {row["Team"] for row in stats_rows} | {row["Opponent"] for row in stats_rows}
    ensure_teams_exist(stats_team_codes, session)
    ensure_players_exist(stats_player_stubs, session)
    stats_result = upsert_weekly_stats(stats_rows, session)

    opportunity_raw = fetch_opportunity(seasons)
    opportunity_rows, opportunity_player_stubs = transform_opportunity(opportunity_raw, session)
    ensure_players_exist(opportunity_player_stubs, session)
    opportunity_result = upsert_opportunity(opportunity_rows, session)

    injuries_raw = fetch_injuries(seasons)
    injuries_rows, injuries_player_stubs = transform_injuries(injuries_raw, session)
    ensure_players_exist(injuries_player_stubs, session)
    injuries_result = upsert_injuries(injuries_rows, session)

    team_stats_raw = fetch_team_weekly_stats(seasons)
    team_stats_rows = transform_team_weekly_stats(team_stats_raw)
    team_stats_codes = {row["Team"] for row in team_stats_rows} | {row["Opponent"] for row in team_stats_rows}
    ensure_teams_exist(team_stats_codes, session)
    team_stats_result = upsert_team_weekly_stats(team_stats_rows, session)

    return {
        "seasons": seasons,
        "teams": teams_result,
        "players": players_result,
        "id_crosswalk_rows": crosswalk_count,
        "games": games_result,
        "weekly_stats": stats_result,
        "opportunity": opportunity_result,
        "injuries": injuries_result,
        "team_weekly_stats": team_stats_result,
    }


def run_draft_data_ingestion(seasons: list[int], session: Session) -> dict:
    """
    Separate, lower-frequency pipeline for draft-prep data: season aggregates,
    draft capital, combine testing, and consensus ADP. Unlike the weekly
    pipeline, this doesn't need to run nightly — draft capital and combine
    results never change once set, and season aggregates only change once a
    week's worth of new games have been played. Run this manually, or on a
    much sparser schedule (e.g. weekly, or a few times during the preseason
    for ADP specifically).

    Assumes sync_players/sync_id_crosswalk have already been run (call
    run_full_ingestion first, or run those two steps standalone).
    """
    season_raw = fetch_seasonal_stats(seasons)
    season_rows, season_player_stubs = transform_season_stats(season_raw, session)
    ensure_players_exist(season_player_stubs, session)
    season_result = upsert_season_stats(season_rows, session)

    draft_raw = fetch_draft_picks()
    draft_rows, draft_player_stubs = transform_draft_profile(draft_raw, session)
    draft_team_codes = {row["DraftedByTeam"] for row in draft_rows}
    ensure_teams_exist(draft_team_codes, session)
    ensure_players_exist(draft_player_stubs, session)
    draft_result = upsert_draft_profile(draft_rows, session)

    combine_raw = fetch_combine()
    combine_rows, combine_player_stubs = transform_combine(combine_raw, session)
    ensure_players_exist(combine_player_stubs, session)
    combine_result = upsert_combine(combine_rows, session)

    # ADP is a point-in-time snapshot — dated today. Run this repeatedly
    # through the preseason to build a time series of market movement.
    adp_raw = fetch_ff_rankings()
    adp_rows, adp_player_stubs = transform_adp(
        adp_raw, session,
        season=max(seasons),
        scoring_format="PPR",
        snapshot_date=datetime.combine(date.today(), datetime.min.time()),
    )
    ensure_players_exist(adp_player_stubs, session)
    adp_result = upsert_adp(adp_rows, session)

    team_season_raw = fetch_team_season_stats(seasons)
    team_season_rows = transform_team_season_stats(team_season_raw)
    ensure_teams_exist({row["Team"] for row in team_season_rows}, session)
    team_season_result = upsert_team_season_stats(team_season_rows, session)

    return {
        "seasons": seasons,
        "season_stats": season_result,
        "draft_profile": draft_result,
        "combine": combine_result,
        "adp": adp_result,
        "team_season_stats": team_season_result,
    }
