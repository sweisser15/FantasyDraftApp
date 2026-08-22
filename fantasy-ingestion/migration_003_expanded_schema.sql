-- ============================================================
-- Migration 003: Expanded schema for richer ML features
-- Run this after your original Players / WeeklyStats / MLModels /
-- PlayerProjections / PlayerIdMap tables already exist.
-- ============================================================

-- ------------------------------------------------------------
-- Teams — dimension table. Replaces the free-text Team column
-- on Players with a real FK, and gives Games something to join to.
-- ------------------------------------------------------------
CREATE TABLE dbo.Teams (
    TeamCode        NVARCHAR(10)   NOT NULL PRIMARY KEY,  -- e.g. 'KC', 'BUF'
    TeamName        NVARCHAR(100)  NOT NULL,              -- e.g. 'Kansas City Chiefs'
    Conference      NVARCHAR(3)    NULL,                  -- 'AFC' / 'NFC'
    Division        NVARCHAR(10)   NULL                   -- 'West', 'East', etc.
);

-- ------------------------------------------------------------
-- Games — schedule/matchup context. Source: nflreadpy.load_schedules()
-- This is what unlocks opponent-adjusted features later
-- (e.g. "RB2 projections against bottom-5 run defense").
-- ------------------------------------------------------------
CREATE TABLE dbo.Games (
    GameId          NVARCHAR(20)   NOT NULL PRIMARY KEY,  -- nflverse's game_id, e.g. '2026_01_KC_BUF'
    Season          INT            NOT NULL,
    Week            INT            NOT NULL,
    GameDate        DATE           NULL,
    HomeTeam        NVARCHAR(10)   NOT NULL FOREIGN KEY REFERENCES dbo.Teams(TeamCode),
    AwayTeam        NVARCHAR(10)   NOT NULL FOREIGN KEY REFERENCES dbo.Teams(TeamCode),
    HomeScore       INT            NULL,
    AwayScore       INT            NULL,
    Roof            NVARCHAR(20)   NULL,                  -- 'outdoors', 'dome', 'retractable'
    Surface         NVARCHAR(20)   NULL,
    SpreadLine      DECIMAL(5,2)   NULL,                  -- Vegas spread, useful game-script feature
    TotalLine       DECIMAL(5,2)   NULL                    -- Vegas over/under
);

CREATE INDEX IX_Games_Season_Week ON dbo.Games(Season, Week);

-- ------------------------------------------------------------
-- PlayerWeeklyStats — replaces the original WeeklyStats table.
-- Wider: adds efficiency/advanced metrics alongside counting stats.
-- Source: nflreadpy.load_player_stats()
-- ------------------------------------------------------------
CREATE TABLE dbo.PlayerWeeklyStats (
    WeeklyStatId        BIGINT IDENTITY PRIMARY KEY,
    PlayerId             NVARCHAR(50)   NOT NULL FOREIGN KEY REFERENCES dbo.Players(PlayerId),
    GameId               NVARCHAR(20)   NULL FOREIGN KEY REFERENCES dbo.Games(GameId),
    Season               INT            NOT NULL,
    Week                 INT            NOT NULL,
    Team                 NVARCHAR(10)   NULL FOREIGN KEY REFERENCES dbo.Teams(TeamCode),
    Opponent             NVARCHAR(10)   NULL FOREIGN KEY REFERENCES dbo.Teams(TeamCode),

    -- Passing
    Completions          INT            NULL,
    Attempts             INT            NULL,
    PassYards            INT            NULL,
    PassTDs              INT            NULL,
    Interceptions        INT            NULL,
    Sacks                INT            NULL,
    SackYards            INT            NULL,
    SackFumbles          INT            NULL,
    SackFumblesLost      INT            NULL,
    PassingAirYards      INT            NULL,             -- total air yards thrown
    PassingYardsAfterCatch INT          NULL,
    PassingFirstDowns    INT            NULL,
    PassingEpa           DECIMAL(7,3)   NULL,              -- expected points added on pass plays

    -- Rushing
    Carries              INT            NULL,
    RushYards            INT            NULL,
    RushTDs              INT            NULL,
    RushingFumbles       INT            NULL,
    RushingFumblesLost   INT            NULL,
    RushingFirstDowns    INT            NULL,
    RushingEpa           DECIMAL(7,3)   NULL,

    -- Receiving
    Targets              INT            NULL,
    Receptions           INT            NULL,
    RecYards              INT           NULL,
    RecTDs                INT           NULL,
    ReceivingFumbles     INT            NULL,
    ReceivingFumblesLost INT            NULL,
    ReceivingAirYards    INT            NULL,             -- air yards on targets thrown to this player
    ReceivingYardsAfterCatch INT        NULL,
    ReceivingFirstDowns  INT            NULL,
    ReceivingEpa         DECIMAL(7,3)   NULL,

    -- Fantasy totals (both scoring formats — cheap to store both, saves recomputing)
    FantasyPoints         DECIMAL(6,2)  NULL,              -- standard (non-PPR)
    FantasyPointsPPR      DECIMAL(6,2)  NULL,

    -- Usage-share metrics (confirmed to live in nflreadpy's load_player_stats(),
    -- not load_ff_opportunity() as originally assumed)
    TargetShare            DECIMAL(5,4) NULL,              -- % of team's targets
    AirYardsShare          DECIMAL(5,4) NULL,              -- % of team's air yards
    Wopr                   DECIMAL(6,3) NULL,              -- Weighted Opportunity Rating
    Racr                   DECIMAL(6,3) NULL,              -- Receiver Air Conversion Ratio

    IngestedAt            DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),

    CONSTRAINT UQ_PlayerWeeklyStats_Player_Season_Week UNIQUE (PlayerId, Season, Week)
);

CREATE INDEX IX_PlayerWeeklyStats_Season_Week ON dbo.PlayerWeeklyStats(Season, Week);
CREATE INDEX IX_PlayerWeeklyStats_PlayerId ON dbo.PlayerWeeklyStats(PlayerId);

-- ------------------------------------------------------------
-- PlayerWeeklyOpportunity — actual vs. EXPECTED fantasy output.
-- Source: nflreadpy.load_ff_opportunity()
--
-- CORRECTED from an earlier design that assumed this table held
-- target-share/WOPR-style usage metrics — those actually live in
-- load_player_stats() and were added to PlayerWeeklyStats above instead.
-- What load_ff_opportunity() actually gives you: actual points/yards/TDs
-- vs. what was EXPECTED given the player's usage, broken down by
-- pass/rec/rush, plus a diff for each.
--
-- Why this matters for ML: the *_diff columns are a direct measure of
-- scoring luck / TD variance — a well-known regression-to-the-mean signal.
-- A player heavily over-performing their expected points (large positive
-- diff) is a "sell high" candidate; heavy under-performance is "buy low".
-- ------------------------------------------------------------
CREATE TABLE dbo.PlayerWeeklyOpportunity (
    OpportunityId         BIGINT IDENTITY PRIMARY KEY,
    PlayerId              NVARCHAR(50)  NOT NULL FOREIGN KEY REFERENCES dbo.Players(PlayerId),
    Season                INT           NOT NULL,
    Week                  INT           NOT NULL,

    PassFantasyPoints           DECIMAL(6,2) NULL,
    PassFantasyPointsExpected   DECIMAL(6,2) NULL,
    PassFantasyPointsDiff       DECIMAL(6,2) NULL,

    RecFantasyPoints            DECIMAL(6,2) NULL,
    RecFantasyPointsExpected    DECIMAL(6,2) NULL,
    RecFantasyPointsDiff        DECIMAL(6,2) NULL,

    RushFantasyPoints           DECIMAL(6,2) NULL,
    RushFantasyPointsExpected   DECIMAL(6,2) NULL,
    RushFantasyPointsDiff       DECIMAL(6,2) NULL,

    TotalFantasyPoints           DECIMAL(6,2) NULL,
    TotalFantasyPointsExpected   DECIMAL(6,2) NULL,
    TotalFantasyPointsDiff       DECIMAL(6,2) NULL,

    TotalTouchdowns              DECIMAL(5,2) NULL,
    TotalTouchdownsExpected      DECIMAL(5,2) NULL,
    TotalTouchdownsDiff          DECIMAL(5,2) NULL,

    TotalYardsGained             DECIMAL(7,2) NULL,
    TotalYardsGainedExpected     DECIMAL(7,2) NULL,
    TotalYardsGainedDiff         DECIMAL(7,2) NULL,

    CONSTRAINT UQ_PlayerWeeklyOpportunity_Player_Season_Week UNIQUE (PlayerId, Season, Week)
);

CREATE INDEX IX_PlayerWeeklyOpportunity_Season_Week ON dbo.PlayerWeeklyOpportunity(Season, Week);

-- ------------------------------------------------------------
-- PlayerInjuries — weekly injury report designations.
-- Source: nflreadpy.load_injuries()
-- Useful both as a projection-confidence feature and a display flag.
-- ------------------------------------------------------------
CREATE TABLE dbo.PlayerInjuries (
    InjuryId              BIGINT IDENTITY PRIMARY KEY,
    PlayerId              NVARCHAR(50)  NOT NULL FOREIGN KEY REFERENCES dbo.Players(PlayerId),
    Season                INT           NOT NULL,
    Week                  INT           NOT NULL,
    ReportStatus          NVARCHAR(20)  NULL,              -- 'Questionable', 'Doubtful', 'Out'
    PracticeStatus        NVARCHAR(30)  NULL,              -- 'Did Not Practice', 'Limited', 'Full'
    InjuryBodyPart        NVARCHAR(50)  NULL,
    UpdatedAt             DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),

    CONSTRAINT UQ_PlayerInjuries_Player_Season_Week UNIQUE (PlayerId, Season, Week)
);

-- ------------------------------------------------------------
-- Update Players to reference the new Teams table properly
-- (run only if your existing Players.Team column is still NVARCHAR free text)
-- ------------------------------------------------------------
-- ALTER TABLE dbo.Players ADD CONSTRAINT FK_Players_Team FOREIGN KEY (Team) REFERENCES dbo.Teams(TeamCode);
