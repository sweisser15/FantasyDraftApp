-- ============================================================
-- Migration 004: Season-level & draft-specific tables
-- Supports models trained for DRAFTING decisions (redraft/dynasty
-- rankings, rookie evaluation, value-vs-ADP) rather than weekly starts.
-- ============================================================

-- ------------------------------------------------------------
-- PlayerSeasonStats — one row per player per season (aggregated totals).
-- Source: nflreadpy.load_seasonal_data(seasons)
-- Feeds multi-year trend features: is usage/production trending up or
-- down across seasons, games missed, career trajectory, etc.
-- ------------------------------------------------------------
DROP TABLE IF EXISTS dbo.PlayerSeasonStats;

CREATE TABLE dbo.PlayerSeasonStats (
    SeasonStatId          BIGINT IDENTITY PRIMARY KEY,
    PlayerId               NVARCHAR(50)  NOT NULL FOREIGN KEY REFERENCES dbo.Players(PlayerId),
    Season                 INT           NOT NULL,
    GamesPlayed             INT          NULL,

    Completions             INT          NULL,
    Attempts                 INT         NULL,
    PassYards                 INT        NULL,
    PassTDs                    INT       NULL,
    Interceptions               INT      NULL,
    PassingEpaTotal              DECIMAL(8,3) NULL,

    Carries                  INT          NULL,
    RushYards                  INT        NULL,
    RushTDs                      INT      NULL,
    RushingEpaTotal               DECIMAL(8,3) NULL,

    Targets                   INT         NULL,
    Receptions                  INT       NULL,
    RecYards                      INT     NULL,
    RecTDs                          INT   NULL,
    ReceivingEpaTotal                DECIMAL(8,3) NULL,

    FantasyPoints              DECIMAL(7,2) NULL,
    FantasyPointsPPR              DECIMAL(7,2) NULL,

    IngestedAt                 DATETIME2   NOT NULL DEFAULT SYSUTCDATETIME(),

    CONSTRAINT UQ_PlayerSeasonStats_Player_Season UNIQUE (PlayerId, Season)
);

CREATE INDEX IX_PlayerSeasonStats_Season ON dbo.PlayerSeasonStats(Season);

-- ------------------------------------------------------------
-- PlayerDraftProfile — NFL draft capital. One row per player (their
-- own draft, not fantasy draft). Source: nflreadpy.load_draft_picks()
--
-- Draft capital (round/overall pick) is one of the single strongest
-- predictors of rookie-year and career outlook, especially before
-- there's any NFL stat history to go on.
-- ------------------------------------------------------------
DROP TABLE IF EXISTS dbo.PlayerDraftProfile;

CREATE TABLE dbo.PlayerDraftProfile (
    PlayerId               NVARCHAR(50)  NOT NULL PRIMARY KEY REFERENCES dbo.Players(PlayerId),
    DraftYear               INT          NULL,
    DraftRound               INT         NULL,
    DraftPickOverall           INT       NULL,
    DraftedByTeam                NVARCHAR(10) NULL FOREIGN KEY REFERENCES dbo.Teams(TeamCode),
    College                    NVARCHAR(100) NULL,
    UpdatedAt                DATETIME2    NOT NULL DEFAULT SYSUTCDATETIME()
);

-- ------------------------------------------------------------
-- PlayerCombineMetrics — athletic testing measurables.
-- Source: nflreadpy.load_combine()
--
-- CONFIRMED: combine data has no gsis_id at all, only pfr_id. The join now
-- goes through PlayerIdMap.PfrId (see migration_005_widen_playeridmap.sql —
-- run that BEFORE this table will populate correctly).
-- ------------------------------------------------------------
DROP TABLE IF EXISTS dbo.PlayerCombineMetrics;

CREATE TABLE dbo.PlayerCombineMetrics (
    PlayerId               NVARCHAR(50)  NOT NULL PRIMARY KEY REFERENCES dbo.Players(PlayerId),
    HeightInches             DECIMAL(4,1) NULL,
    WeightLbs                  INT       NULL,
    FortyYardDash                DECIMAL(4,2) NULL,
    VerticalJumpInches             DECIMAL(4,1) NULL,
    BenchPressReps                   INT NULL,
    BroadJumpInches                    DECIMAL(5,1) NULL,
    ThreeConeSeconds                     DECIMAL(4,2) NULL,
    ShuttleSeconds                         DECIMAL(4,2) NULL,
    UpdatedAt                DATETIME2    NOT NULL DEFAULT SYSUTCDATETIME()
);

-- ------------------------------------------------------------
-- PlayerADPSnapshot — consensus draft market data over time.
-- Source: nflreadpy.load_ff_rankings() (FantasyPros-derived consensus)
--
-- CORRECTED from the original design: this source carries no literal ADP
-- figure. The real fields are ECR (Expert Consensus Rank), the best/worst
-- range across individual experts' rankings, and rostership % — all decent
-- market-value signals, just not "average draft position" specifically.
-- ADP/PositionRank stay nullable here for a future source that does carry
-- them (e.g. a real draft-room ADP feed).
--
-- Snapshotted (not a single current value) so you can track ranking
-- movement through the preseason and compare your model's valuation
-- against the market at any point in time.
-- ------------------------------------------------------------
DROP TABLE IF EXISTS dbo.PlayerADPSnapshot;

CREATE TABLE dbo.PlayerADPSnapshot (
    AdpSnapshotId           BIGINT IDENTITY PRIMARY KEY,
    PlayerId                 NVARCHAR(50) NOT NULL FOREIGN KEY REFERENCES dbo.Players(PlayerId),
    Season                    INT         NOT NULL,
    ScoringFormat                NVARCHAR(20) NOT NULL,   -- 'PPR', 'HalfPPR', 'Standard'
    SnapshotDate                   DATE     NOT NULL,
    ADP                               DECIMAL(6,2) NULL,   -- not available from ff_rankings; reserved for a future ADP source
    PositionRank                       INT    NULL,        -- not available from ff_rankings; reserved for a future source
    ExpertConsensusRank                  INT  NULL,        -- overall ECR — the actual market-rank signal from this source
    BestRank                                INT NULL,       -- most optimistic individual expert rank
    WorstRank                                INT NULL,      -- most pessimistic individual expert rank
    OwnershipPct                              DECIMAL(5,2) NULL, -- average rostership % across platforms

    CONSTRAINT UQ_PlayerADPSnapshot UNIQUE (PlayerId, Season, ScoringFormat, SnapshotDate)
);

CREATE INDEX IX_PlayerADPSnapshot_Season ON dbo.PlayerADPSnapshot(Season, ScoringFormat);
