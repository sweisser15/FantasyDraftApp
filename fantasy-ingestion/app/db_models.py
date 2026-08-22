from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Numeric, DateTime, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Player(Base):
    """Mirrors the Players table you're creating in SSMS. PlayerId is Sleeper's player_id."""
    __tablename__ = "Players"

    PlayerId = Column(String(50), primary_key=True)
    FullName = Column(String(100), nullable=False)
    Position = Column(String(10), nullable=False)
    Team = Column(String(10), nullable=True)
    Status = Column(String(50), nullable=True)
    CreatedAt = Column(DateTime, default=utcnow, nullable=False)
    UpdatedAt = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class Team(Base):
    """Mirrors the Teams table — dimension table for NFL teams."""
    __tablename__ = "Teams"

    TeamCode = Column(String(10), primary_key=True)
    TeamName = Column(String(100), nullable=False)
    Conference = Column(String(3), nullable=True)
    Division = Column(String(10), nullable=True)


class Game(Base):
    """Mirrors the Games table — schedule/matchup context, sourced from load_schedules()."""
    __tablename__ = "Games"

    GameId = Column(String(20), primary_key=True)
    Season = Column(Integer, nullable=False)
    Week = Column(Integer, nullable=False)
    GameDate = Column(DateTime, nullable=True)
    HomeTeam = Column(String(10), ForeignKey("Teams.TeamCode"), nullable=False)
    AwayTeam = Column(String(10), ForeignKey("Teams.TeamCode"), nullable=False)
    HomeScore = Column(Integer, nullable=True)
    AwayScore = Column(Integer, nullable=True)
    Roof = Column(String(20), nullable=True)
    Surface = Column(String(20), nullable=True)
    SpreadLine = Column(Numeric(5, 2), nullable=True)
    TotalLine = Column(Numeric(5, 2), nullable=True)


class PlayerWeeklyStat(Base):
    """
    Mirrors the PlayerWeeklyStats table (replaces the original WeeklyStats).
    Wider than before — includes efficiency/advanced metrics (EPA, air yards)
    alongside counting stats. PlayerId is Sleeper's player_id (post-crosswalk).
    """
    __tablename__ = "PlayerWeeklyStats"

    WeeklyStatId = Column(Integer, primary_key=True, autoincrement=True)
    PlayerId = Column(String(50), ForeignKey("Players.PlayerId"), nullable=False)
    GameId = Column(String(20), ForeignKey("Games.GameId"), nullable=True)
    Season = Column(Integer, nullable=False)
    Week = Column(Integer, nullable=False)
    Team = Column(String(10), ForeignKey("Teams.TeamCode"), nullable=True)
    Opponent = Column(String(10), ForeignKey("Teams.TeamCode"), nullable=True)

    # Passing
    Completions = Column(Integer, nullable=True)
    Attempts = Column(Integer, nullable=True)
    PassYards = Column(Integer, nullable=True)
    PassTDs = Column(Integer, nullable=True)
    Interceptions = Column(Integer, nullable=True)
    Sacks = Column(Integer, nullable=True)
    SackYards = Column(Integer, nullable=True)
    SackFumbles = Column(Integer, nullable=True)
    SackFumblesLost = Column(Integer, nullable=True)
    PassingAirYards = Column(Integer, nullable=True)
    PassingYardsAfterCatch = Column(Integer, nullable=True)
    PassingFirstDowns = Column(Integer, nullable=True)
    PassingEpa = Column(Numeric(7, 3), nullable=True)

    # Rushing
    Carries = Column(Integer, nullable=True)
    RushYards = Column(Integer, nullable=True)
    RushTDs = Column(Integer, nullable=True)
    RushingFumbles = Column(Integer, nullable=True)
    RushingFumblesLost = Column(Integer, nullable=True)
    RushingFirstDowns = Column(Integer, nullable=True)
    RushingEpa = Column(Numeric(7, 3), nullable=True)

    # Receiving
    Targets = Column(Integer, nullable=True)
    Receptions = Column(Integer, nullable=True)
    RecYards = Column(Integer, nullable=True)
    RecTDs = Column(Integer, nullable=True)
    ReceivingFumbles = Column(Integer, nullable=True)
    ReceivingFumblesLost = Column(Integer, nullable=True)
    ReceivingAirYards = Column(Integer, nullable=True)
    ReceivingYardsAfterCatch = Column(Integer, nullable=True)
    ReceivingFirstDowns = Column(Integer, nullable=True)
    ReceivingEpa = Column(Numeric(7, 3), nullable=True)

    # Fantasy totals
    FantasyPoints = Column(Numeric(6, 2), nullable=True)
    FantasyPointsPPR = Column(Numeric(6, 2), nullable=True)

    # Usage-share metrics (these actually live in load_player_stats(), not
    # load_ff_opportunity() as originally assumed — see transform.py notes)
    TargetShare = Column(Numeric(5, 4), nullable=True)
    AirYardsShare = Column(Numeric(5, 4), nullable=True)
    Wopr = Column(Numeric(6, 3), nullable=True)
    Racr = Column(Numeric(6, 3), nullable=True)

    IngestedAt = Column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("PlayerId", "Season", "Week", name="UQ_PlayerWeeklyStats_Player_Season_Week"),
    )


class PlayerWeeklyOpportunity(Base):
    """
    Mirrors PlayerWeeklyOpportunity — actual vs. EXPECTED fantasy output,
    sourced from load_ff_opportunity(). The *_diff columns are a direct
    measure of TD/scoring luck: a player heavily outperforming their expected
    points is a classic "sell high" signal (due for regression), and heavy
    underperformance is a "buy low" signal. This is a materially different
    (and arguably more useful) feature set than the original design assumed —
    see the corrected column mapping in transform.py.
    """
    __tablename__ = "PlayerWeeklyOpportunity"

    OpportunityId = Column(Integer, primary_key=True, autoincrement=True)
    PlayerId = Column(String(50), ForeignKey("Players.PlayerId"), nullable=False)
    Season = Column(Integer, nullable=False)
    Week = Column(Integer, nullable=False)

    PassFantasyPoints = Column(Numeric(6, 2), nullable=True)
    PassFantasyPointsExpected = Column(Numeric(6, 2), nullable=True)
    PassFantasyPointsDiff = Column(Numeric(6, 2), nullable=True)

    RecFantasyPoints = Column(Numeric(6, 2), nullable=True)
    RecFantasyPointsExpected = Column(Numeric(6, 2), nullable=True)
    RecFantasyPointsDiff = Column(Numeric(6, 2), nullable=True)

    RushFantasyPoints = Column(Numeric(6, 2), nullable=True)
    RushFantasyPointsExpected = Column(Numeric(6, 2), nullable=True)
    RushFantasyPointsDiff = Column(Numeric(6, 2), nullable=True)

    TotalFantasyPoints = Column(Numeric(6, 2), nullable=True)
    TotalFantasyPointsExpected = Column(Numeric(6, 2), nullable=True)
    TotalFantasyPointsDiff = Column(Numeric(6, 2), nullable=True)

    TotalTouchdowns = Column(Numeric(5, 2), nullable=True)
    TotalTouchdownsExpected = Column(Numeric(5, 2), nullable=True)
    TotalTouchdownsDiff = Column(Numeric(5, 2), nullable=True)

    TotalYardsGained = Column(Numeric(7, 2), nullable=True)
    TotalYardsGainedExpected = Column(Numeric(7, 2), nullable=True)
    TotalYardsGainedDiff = Column(Numeric(7, 2), nullable=True)

    __table_args__ = (
        UniqueConstraint("PlayerId", "Season", "Week", name="UQ_PlayerWeeklyOpportunity_Player_Season_Week"),
    )


class PlayerSeasonStat(Base):
    """Mirrors PlayerSeasonStats — season-level aggregates, sourced from load_seasonal_data()."""
    __tablename__ = "PlayerSeasonStats"

    SeasonStatId = Column(Integer, primary_key=True, autoincrement=True)
    PlayerId = Column(String(50), ForeignKey("Players.PlayerId"), nullable=False)
    Season = Column(Integer, nullable=False)
    GamesPlayed = Column(Integer, nullable=True)

    Completions = Column(Integer, nullable=True)
    Attempts = Column(Integer, nullable=True)
    PassYards = Column(Integer, nullable=True)
    PassTDs = Column(Integer, nullable=True)
    Interceptions = Column(Integer, nullable=True)
    PassingEpaTotal = Column(Numeric(8, 3), nullable=True)

    Carries = Column(Integer, nullable=True)
    RushYards = Column(Integer, nullable=True)
    RushTDs = Column(Integer, nullable=True)
    RushingEpaTotal = Column(Numeric(8, 3), nullable=True)

    Targets = Column(Integer, nullable=True)
    Receptions = Column(Integer, nullable=True)
    RecYards = Column(Integer, nullable=True)
    RecTDs = Column(Integer, nullable=True)
    ReceivingEpaTotal = Column(Numeric(8, 3), nullable=True)

    FantasyPoints = Column(Numeric(7, 2), nullable=True)
    FantasyPointsPPR = Column(Numeric(7, 2), nullable=True)

    IngestedAt = Column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("PlayerId", "Season", name="UQ_PlayerSeasonStats_Player_Season"),
    )


class PlayerDraftProfile(Base):
    """Mirrors PlayerDraftProfile — NFL draft capital, sourced from load_draft_picks()."""
    __tablename__ = "PlayerDraftProfile"

    PlayerId = Column(String(50), ForeignKey("Players.PlayerId"), primary_key=True)
    DraftYear = Column(Integer, nullable=True)
    DraftRound = Column(Integer, nullable=True)
    DraftPickOverall = Column(Integer, nullable=True)
    DraftedByTeam = Column(String(10), ForeignKey("Teams.TeamCode"), nullable=True)
    College = Column(String(100), nullable=True)
    UpdatedAt = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class PlayerCombineMetrics(Base):
    """
    Mirrors PlayerCombineMetrics — athletic testing, sourced from load_combine().
    NOTE: combine data is keyed by pfr_id upstream — see the join caveat in
    migration_004_draft_tables.sql before trusting this join is complete.
    """
    __tablename__ = "PlayerCombineMetrics"

    PlayerId = Column(String(50), ForeignKey("Players.PlayerId"), primary_key=True)
    HeightInches = Column(Numeric(4, 1), nullable=True)
    WeightLbs = Column(Integer, nullable=True)
    FortyYardDash = Column(Numeric(4, 2), nullable=True)
    VerticalJumpInches = Column(Numeric(4, 1), nullable=True)
    BenchPressReps = Column(Integer, nullable=True)
    BroadJumpInches = Column(Numeric(5, 1), nullable=True)
    ThreeConeSeconds = Column(Numeric(4, 2), nullable=True)
    ShuttleSeconds = Column(Numeric(4, 2), nullable=True)
    UpdatedAt = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class PlayerADPSnapshot(Base):
    """
    Mirrors PlayerADPSnapshot — consensus draft market data over time, sourced
    from load_ff_rankings(). CORRECTED from the original design: this source
    has no literal ADP figure — ECR (Expert Consensus Rank), the best/worst
    range across individual experts, and rostership % are what's actually
    available. ADP/PositionRank stay nullable for a future source that does
    carry them.
    """
    __tablename__ = "PlayerADPSnapshot"

    AdpSnapshotId = Column(Integer, primary_key=True, autoincrement=True)
    PlayerId = Column(String(50), ForeignKey("Players.PlayerId"), nullable=False)
    Season = Column(Integer, nullable=False)
    ScoringFormat = Column(String(20), nullable=False)
    SnapshotDate = Column(DateTime, nullable=False)
    ADP = Column(Numeric(6, 2), nullable=True)
    PositionRank = Column(Integer, nullable=True)
    ExpertConsensusRank = Column(Integer, nullable=True)
    BestRank = Column(Integer, nullable=True)
    WorstRank = Column(Integer, nullable=True)
    OwnershipPct = Column(Numeric(5, 2), nullable=True)

    __table_args__ = (
        UniqueConstraint("PlayerId", "Season", "ScoringFormat", "SnapshotDate", name="UQ_PlayerADPSnapshot"),
    )


class PlayerInjury(Base):
    """Mirrors PlayerInjuries — weekly injury report designations, sourced from load_injuries()."""
    __tablename__ = "PlayerInjuries"

    InjuryId = Column(Integer, primary_key=True, autoincrement=True)
    PlayerId = Column(String(50), ForeignKey("Players.PlayerId"), nullable=False)
    Season = Column(Integer, nullable=False)
    Week = Column(Integer, nullable=False)
    ReportStatus = Column(String(20), nullable=True)
    PracticeStatus = Column(String(50), nullable=True)
    InjuryBodyPart = Column(String(255), nullable=True)
    UpdatedAt = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("PlayerId", "Season", "Week", name="UQ_PlayerInjuries_Player_Season_Week"),
    )


class TeamWeeklyStat(Base):
    """
    Mirrors TeamWeeklyStats — team-level weekly aggregated stats, sourced
    from load_team_stats(). Assumed (unverified) to share the same column
    set as load_player_stats(), just totaled per team — verify against
    real output before trusting the mapping in transform.py.
    """
    __tablename__ = "TeamWeeklyStats"

    TeamStatId = Column(Integer, primary_key=True, autoincrement=True)
    Team = Column(String(10), ForeignKey("Teams.TeamCode"), nullable=False)
    Season = Column(Integer, nullable=False)
    Week = Column(Integer, nullable=False)
    GameId = Column(String(20), ForeignKey("Games.GameId"), nullable=True)
    Opponent = Column(String(10), ForeignKey("Teams.TeamCode"), nullable=True)

    Completions = Column(Integer, nullable=True)
    Attempts = Column(Integer, nullable=True)
    PassYards = Column(Integer, nullable=True)
    PassTDs = Column(Integer, nullable=True)
    Interceptions = Column(Integer, nullable=True)
    Sacks = Column(Integer, nullable=True)
    SackYards = Column(Integer, nullable=True)
    PassingEpa = Column(Numeric(8, 3), nullable=True)
    Carries = Column(Integer, nullable=True)
    RushYards = Column(Integer, nullable=True)
    RushTDs = Column(Integer, nullable=True)
    RushingEpa = Column(Numeric(8, 3), nullable=True)
    Targets = Column(Integer, nullable=True)
    Receptions = Column(Integer, nullable=True)
    RecYards = Column(Integer, nullable=True)
    RecTDs = Column(Integer, nullable=True)
    ReceivingEpa = Column(Numeric(8, 3), nullable=True)

    DefSacks = Column(Integer, nullable=True)
    DefInterceptions = Column(Integer, nullable=True)
    DefTDs = Column(Integer, nullable=True)
    DefFumblesForced = Column(Integer, nullable=True)

    FieldGoalsMade = Column(Integer, nullable=True)
    FieldGoalsAttempted = Column(Integer, nullable=True)
    ExtraPointsMade = Column(Integer, nullable=True)

    FantasyPoints = Column(Numeric(7, 2), nullable=True)
    FantasyPointsPPR = Column(Numeric(7, 2), nullable=True)

    IngestedAt = Column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("Team", "Season", "Week", name="UQ_TeamWeeklyStats_Team_Season_Week"),
    )


class TeamSeasonStat(Base):
    """Mirrors TeamSeasonStats — team-level season aggregates, sourced from load_team_stats()."""
    __tablename__ = "TeamSeasonStats"

    TeamSeasonStatId = Column(Integer, primary_key=True, autoincrement=True)
    Team = Column(String(10), ForeignKey("Teams.TeamCode"), nullable=False)
    Season = Column(Integer, nullable=False)
    GamesPlayed = Column(Integer, nullable=True)

    Completions = Column(Integer, nullable=True)
    Attempts = Column(Integer, nullable=True)
    PassYards = Column(Integer, nullable=True)
    PassTDs = Column(Integer, nullable=True)
    Interceptions = Column(Integer, nullable=True)
    PassingEpaTotal = Column(Numeric(8, 3), nullable=True)
    Carries = Column(Integer, nullable=True)
    RushYards = Column(Integer, nullable=True)
    RushTDs = Column(Integer, nullable=True)
    RushingEpaTotal = Column(Numeric(8, 3), nullable=True)
    Targets = Column(Integer, nullable=True)
    Receptions = Column(Integer, nullable=True)
    RecYards = Column(Integer, nullable=True)
    RecTDs = Column(Integer, nullable=True)
    ReceivingEpaTotal = Column(Numeric(8, 3), nullable=True)

    DefSacks = Column(Integer, nullable=True)
    DefInterceptions = Column(Integer, nullable=True)
    DefTDs = Column(Integer, nullable=True)

    FantasyPoints = Column(Numeric(7, 2), nullable=True)
    FantasyPointsPPR = Column(Numeric(7, 2), nullable=True)

    IngestedAt = Column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("Team", "Season", name="UQ_TeamSeasonStats_Team_Season"),
    )


class PlayerIdMap(Base):
    """
    NEW TABLE — not in your original schema.

    Bridges Sleeper's player_id to the various ID schemes nflverse's sources
    use: GSIS (weekly/season stats, schedules, injuries), PFR (combine data),
    and FantasyPros (consensus rankings/ECR). Widened beyond just GSIS/Sleeper
    after discovering combine and ff_rankings data don't carry gsis_id at all.

    Add this to your SSMS schema:

    CREATE TABLE dbo.PlayerIdMap (
        GsisId        NVARCHAR(20)  NOT NULL PRIMARY KEY,
        SleeperId     NVARCHAR(50)  NULL,
        PfrId         NVARCHAR(20)  NULL,
        FantasyProsId NVARCHAR(20)  NULL,
        YahooId       NVARCHAR(20)  NULL,
        CbsId         NVARCHAR(20)  NULL,
        FullName      NVARCHAR(100) NULL,
        UpdatedAt     DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
    );

    If you already created the original 4-column version, run instead:
        ALTER TABLE dbo.PlayerIdMap ADD
            PfrId NVARCHAR(20) NULL,
            FantasyProsId NVARCHAR(20) NULL,
            YahooId NVARCHAR(20) NULL,
            CbsId NVARCHAR(20) NULL;
    """
    __tablename__ = "PlayerIdMap"

    GsisId = Column(String(20), primary_key=True)
    SleeperId = Column(String(50), nullable=True)
    PfrId = Column(String(20), nullable=True)
    FantasyProsId = Column(String(20), nullable=True)
    YahooId = Column(String(20), nullable=True)
    CbsId = Column(String(20), nullable=True)
    FullName = Column(String(100), nullable=True)
    UpdatedAt = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)
