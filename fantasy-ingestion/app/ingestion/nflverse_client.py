import polars as pl
import nflreadpy as nfl


def fetch_weekly_stats(seasons: list[int]) -> pl.DataFrame:
    """
    Pulls player-week stat lines from nflverse for the given seasons.
    Returns a Polars DataFrame keyed by nflverse's GSIS player_id (NOT Sleeper's id —
    see id_crosswalk.py for the translation step).

    NOTE: nflreadpy's exact column names have shifted across versions in the past
    (e.g. "recent_team" vs "team"). Before running a full backfill, open a notebook
    and run:

        import nflreadpy as nfl
        df = nfl.load_player_stats([2025])
        print(df.columns)

    ...and adjust the column references in transform.py to match what you see.
    """
    return nfl.load_player_stats(seasons, summary_level="week")


def fetch_id_crosswalk() -> pl.DataFrame:
    """
    Pulls the DynastyProcess player ID mapping table, which links nflverse's gsis_id
    to Sleeper's player_id (among others). This is what lets us translate incoming
    stats onto the Sleeper-keyed Players table.

    Same caveat as above — verify column names (gsis_id, sleeper_id, name) against
    whatever nflreadpy currently returns before trusting this in production.
    """
    return nfl.load_ff_playerids()


def fetch_schedules(seasons: list[int]) -> pl.DataFrame:
    """
    Pulls game/schedule data — matchups, scores, Vegas lines, venue info.
    Populates the Games table, which gives you opponent context for
    matchup-adjusted features later (e.g. run defense rank faced this week).
    """
    return nfl.load_schedules(seasons)


def fetch_opportunity(seasons: list[int]) -> pl.DataFrame:
    """
    Pulls usage-based "expected fantasy points" data (target share, air yards
    share, WOPR, expected points) from the ffopportunity model. These features
    are considerably more stable week-to-week than raw scoring output, since
    they measure opportunity rather than finishing (TD variance/luck).
    """
    return nfl.load_ff_opportunity(seasons, stat_type="weekly")


def fetch_injuries(seasons: list[int]) -> pl.DataFrame:
    """
    Pulls weekly injury report designations (Questionable/Doubtful/Out,
    practice participation). Useful both as a projection-confidence
    feature and as a UI flag.
    """
    return nfl.load_injuries(seasons)


def fetch_seasonal_stats(seasons: list[int]) -> pl.DataFrame:
    """
    Pulls season-aggregated player stats — feeds multi-year trend features
    (usage trending up/down, games missed, career trajectory) for draft-prep
    models rather than single-week projections.

    NOTE: nflreadpy has no separate load_seasonal_data() function — season
    aggregates come from the same load_player_stats() used for weekly data,
    just with summary_level="reg" instead of "week".
    """
    return nfl.load_player_stats(seasons, summary_level="reg")


def fetch_draft_picks() -> pl.DataFrame:
    """
    Pulls historical NFL draft picks (round, overall pick, college, drafting
    team). Draft capital is one of the strongest predictors of rookie/career
    outlook, especially before a player has any NFL stat history.
    """
    return nfl.load_draft_picks()


def fetch_combine() -> pl.DataFrame:
    """
    Pulls combine athletic testing data (40 time, vertical, bench, etc.).
    CAVEAT: this is keyed by pfr_id upstream, not gsis_id — verify the join
    path works for your data before relying on it (see migration notes).
    """
    return nfl.load_combine()


def fetch_ff_rankings() -> pl.DataFrame:
    """
    Pulls consensus fantasy rankings/ADP (FantasyPros-derived, via nflverse).
    This is your market-value comparison point for a "draft value" model —
    where does your model's ranking diverge from what the market thinks.
    """
    return nfl.load_ff_rankings()


def fetch_team_weekly_stats(seasons: list[int]) -> pl.DataFrame:
    """
    Pulls team-level weekly aggregated stats — same underlying stat set as
    load_player_stats() (assumed, unverified — check columns before trusting
    transform.py's mapping), just totaled per team instead of per player.
    Feeds matchup-adjustment features (e.g. this team's pass defense allowed
    X EPA/play over the last 4 weeks).
    """
    return nfl.load_team_stats(seasons, summary_level="week")


def fetch_team_season_stats(seasons: list[int]) -> pl.DataFrame:
    """Pulls team-level season-aggregated stats, mirroring fetch_team_weekly_stats."""
    return nfl.load_team_stats(seasons, summary_level="reg")
