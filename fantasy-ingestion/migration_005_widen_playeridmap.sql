-- ============================================================
-- Migration 005: Widen PlayerIdMap
--
-- PlayerIdMap was originally created early on (see the docstring in
-- app/db_models.py from when the ingestion service was first built) with
-- just GsisId, SleeperId, and FullName. That's not enough to join everything:
-- combine data is keyed by PFR id, and consensus rankings (ECR) data is
-- keyed by FantasyPros' own id — neither carries gsis_id or sleeper_id.
--
-- Run this BEFORE re-running /ingest/draft-data, or combine and ADP/ECR
-- data will silently fail to join (you'll see it in the "skipped" log lines).
-- ============================================================

-- If PlayerIdMap doesn't exist yet, create the full widened version:
-- CREATE TABLE dbo.PlayerIdMap (
--     GsisId        NVARCHAR(20)  NOT NULL PRIMARY KEY,
--     SleeperId     NVARCHAR(50)  NULL,
--     PfrId         NVARCHAR(20)  NULL,
--     FantasyProsId NVARCHAR(20)  NULL,
--     YahooId       NVARCHAR(20)  NULL,
--     CbsId         NVARCHAR(20)  NULL,
--     FullName      NVARCHAR(100) NULL,
--     UpdatedAt     DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
-- );

-- PlayerIdMap already exists with these columns from an earlier run —
-- drop and re-add them so this script is safely re-runnable.
ALTER TABLE dbo.PlayerIdMap DROP COLUMN IF EXISTS PfrId;
ALTER TABLE dbo.PlayerIdMap DROP COLUMN IF EXISTS FantasyProsId;
ALTER TABLE dbo.PlayerIdMap DROP COLUMN IF EXISTS YahooId;
ALTER TABLE dbo.PlayerIdMap DROP COLUMN IF EXISTS CbsId;

ALTER TABLE dbo.PlayerIdMap ADD
    PfrId NVARCHAR(20) NULL,
    FantasyProsId NVARCHAR(20) NULL,
    YahooId NVARCHAR(20) NULL,
    CbsId NVARCHAR(20) NULL;
