-- ============================================================
-- Migration 006: Team-level weekly & season stats
-- Source: nflreadpy.load_team_stats(seasons, summary_level="week"/"reg")
--
-- HYPOTHESIS TO VERIFY: load_team_stats() is assumed to share the same
-- underlying stat columns as load_player_stats() (confirmed in earlier
-- migrations), just aggregated by team instead of by player — i.e. team
-- totals for passing/rushing/receiving/defense/special teams, keyed by
-- Team + Season + Week instead of PlayerId + Season + Week. This is a
-- reasonable bet given how nflverse structures these two functions, but
-- UNVERIFIED — run this in your notebook before trusting the column
-- mapping in transform.py:
--   import nflreadpy as nfl
--   print(nfl.load_team_stats([2025], summary_level="week").columns)
-- ============================================================

DROP TABLE IF EXISTS dbo.TeamWeeklyStats;

CREATE TABLE dbo.TeamWeeklyStats (
    TeamStatId            BIGINT IDENTITY PRIMARY KEY,
    Team                   NVARCHAR(10)  NOT NULL FOREIGN KEY REFERENCES dbo.Teams(TeamCode),
    Season                 INT           NOT NULL,
    Week                    INT          NOT NULL,
    GameId                    NVARCHAR(20) NULL FOREIGN KEY REFERENCES dbo.Games(GameId),
    Opponent                    NVARCHAR(10) NULL FOREIGN KEY REFERENCES dbo.Teams(TeamCode),

    -- Offense
    Completions              INT          NULL,
    Attempts                  INT         NULL,
    PassYards                   INT       NULL,
    PassTDs                       INT     NULL,
    Interceptions                   INT   NULL,
    Sacks                             INT NULL,
    SackYards                           INT NULL,
    PassingEpa                            DECIMAL(8,3) NULL,
    Carries                          INT     NULL,
    RushYards                          INT   NULL,
    RushTDs                              INT NULL,
    RushingEpa                             DECIMAL(8,3) NULL,
    Targets                          INT     NULL,
    Receptions                        INT    NULL,
    RecYards                            INT  NULL,
    RecTDs                                INT NULL,
    ReceivingEpa                           DECIMAL(8,3) NULL,

    -- Defense (team-aggregated defensive production, not "yards allowed" —
    -- that would need to be derived by joining the opponent's offensive row
    -- for the same GameId, since nflverse doesn't appear to expose a direct
    -- "allowed" stat set)
    DefSacks                          INT    NULL,
    DefInterceptions                   INT   NULL,
    DefTDs                               INT  NULL,
    DefFumblesForced                      INT NULL,

    -- Special teams / kicking
    FieldGoalsMade                     INT    NULL,
    FieldGoalsAttempted                  INT  NULL,
    ExtraPointsMade                        INT NULL,

    FantasyPoints             DECIMAL(7,2) NULL,
    FantasyPointsPPR            DECIMAL(7,2) NULL,

    IngestedAt               DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),

    CONSTRAINT UQ_TeamWeeklyStats_Team_Season_Week UNIQUE (Team, Season, Week)
);

CREATE INDEX IX_TeamWeeklyStats_Season_Week ON dbo.TeamWeeklyStats(Season, Week);

DROP TABLE IF EXISTS dbo.TeamSeasonStats;

CREATE TABLE dbo.TeamSeasonStats (
    TeamSeasonStatId      BIGINT IDENTITY PRIMARY KEY,
    Team                   NVARCHAR(10)  NOT NULL FOREIGN KEY REFERENCES dbo.Teams(TeamCode),
    Season                  INT          NOT NULL,
    GamesPlayed               INT        NULL,

    Completions              INT          NULL,
    Attempts                  INT         NULL,
    PassYards                   INT       NULL,
    PassTDs                       INT     NULL,
    Interceptions                   INT   NULL,
    PassingEpaTotal                   DECIMAL(8,3) NULL,
    Carries                          INT     NULL,
    RushYards                          INT   NULL,
    RushTDs                              INT NULL,
    RushingEpaTotal                        DECIMAL(8,3) NULL,
    Targets                          INT     NULL,
    Receptions                        INT    NULL,
    RecYards                            INT  NULL,
    RecTDs                                INT NULL,
    ReceivingEpaTotal                       DECIMAL(8,3) NULL,

    DefSacks                          INT    NULL,
    DefInterceptions                   INT   NULL,
    DefTDs                               INT  NULL,

    FantasyPoints              DECIMAL(7,2) NULL,
    FantasyPointsPPR              DECIMAL(7,2) NULL,

    IngestedAt                DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),

    CONSTRAINT UQ_TeamSeasonStats_Team_Season UNIQUE (Team, Season)
);

CREATE INDEX IX_TeamSeasonStats_Season ON dbo.TeamSeasonStats(Season);
