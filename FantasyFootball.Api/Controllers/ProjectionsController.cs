using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using FantasyFootball.Api.Data;

namespace FantasyFootball.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class ProjectionsController : ControllerBase
{
    private readonly FantasyDbContext _db;

    public ProjectionsController(FantasyDbContext db) => _db = db;

    // GET /api/projections?season=2026&week=1&position=RB
    [HttpGet]
    public async Task<IActionResult> GetProjections(int season, int week, string? position = null)
    {
        var query = _db.PlayerProjections
            .Include(p => p.Player)
            .Where(p => p.Season == season && p.Week == week);

        if (!string.IsNullOrEmpty(position))
            query = query.Where(p => p.Player.Position == position);

        var results = await query
            .OrderByDescending(p => p.ProjectedPoints)
            .Select(p => new
            {
                p.Player.PlayerId,
                p.Player.FullName,
                p.Player.Position,
                p.Player.Team,
                p.ProjectedPoints,
                p.ConfidenceLow,
                p.ConfidenceHigh
            })
            .ToListAsync();

        return Ok(results);
    }

    // GET /api/projections/draft-rankings/models
    // Lists every trained model, most recent first — powers the model-selector
    // dropdown. Not season-scoped: with one model at a time per notebook run,
    // a model's data can span both current-year projections and many years
    // of historical predictions, so filtering by a single season doesn't fit.
    [HttpGet("draft-rankings/models")]
    public async Task<IActionResult> GetAvailableModels()
    {
        var models = await _db.MLModels
            .OrderByDescending(m => m.ModelId)
            .Select(m => new
            {
                m.ModelId,
                m.ModelName,
                m.ModelVersion,
                m.TrainedAt,
                m.Notes
            })
            .ToListAsync();

        return Ok(models);
    }

    // GET /api/projections/draft-rankings?season=2026&position=RB&modelId=4
    // Season-long draft rankings (Week=0 convention — see the ML notebook's
    // write-back cell for why). Joins the latest ADP/ECR snapshot per player
    // so the frontend can show the same "value vs market" comparison the
    // notebook computes, without duplicating that logic client-side.
    [HttpGet("draft-rankings")]
    public async Task<IActionResult> GetDraftRankings(int season, string? position = null, int? modelId = null)
    {
        // If the caller didn't pick a specific model, fall back to the most
        // recently trained one for this season rather than mixing rows from
        // multiple retrained models together.
        var targetModelId = modelId;
        if (targetModelId is null)
        {
            targetModelId = await _db.PlayerProjections
                .Where(p => p.Season == season && p.Week == 0)
                .OrderByDescending(p => p.ModelId)
                .Select(p => (int?)p.ModelId)
                .FirstOrDefaultAsync();
        }

        if (targetModelId is null)
            return Ok(Array.Empty<object>());

        var projectionsQuery = _db.PlayerProjections
            .Include(p => p.Player)
            .Where(p => p.Season == season && p.Week == 0 && p.ModelId == targetModelId);

        if (!string.IsNullOrEmpty(position))
            projectionsQuery = projectionsQuery.Where(p => p.Player.Position == position);

        var projections = await projectionsQuery
            .OrderByDescending(p => p.ProjectedPoints)
            .ToListAsync();

        // Latest ADP/ECR snapshot per player. Done in-memory rather than as
        // a GroupBy(...).Select(g => g.OrderByDescending(...).First()) query
        // — that pattern is a known EF Core translation pain point and often
        // throws at runtime rather than generating valid SQL. A season's
        // worth of snapshot rows is small enough that materializing first is
        // simpler and safer than fighting the query translator.
        var allSnapshotsThisSeason = await _db.PlayerADPSnapshots
            .Where(a => a.Season == season)
            .ToListAsync();

        var latestAdpByPlayer = allSnapshotsThisSeason
            .GroupBy(a => a.PlayerId)
            .Select(g => g.OrderByDescending(a => a.SnapshotDate).First())
            .ToDictionary(a => a.PlayerId);

        // Rank is assigned post-query (in memory) since it depends on the
        // final sort order — simplest correct approach at this row count.
        var results = projections.Select((p, index) =>
        {
            latestAdpByPlayer.TryGetValue(p.PlayerId, out var adp);
            var modelRank = index + 1;

            return new
            {
                ModelRank = modelRank,
                p.Player.PlayerId,
                p.Player.FullName,
                p.Player.Position,
                p.Player.Team,
                p.ProjectedPoints,
                ExpertConsensusRank = adp?.ExpertConsensusRank,
                ValueVsECR = adp?.ExpertConsensusRank is int ecr ? ecr - modelRank : (int?)null,
            };
        });

        return Ok(results);
    }

    // GET /api/projections/draft-rankings/history?modelId=4&position=RB
    // Retrospective accuracy: how this model's predictions compared to
    // actual outcomes across every past season it's been evaluated against
    // (see the notebook's Step 7). Grouped by TargetSeason so the frontend
    // can show one section per historical season.
    [HttpGet("draft-rankings/history")]
    public async Task<IActionResult> GetModelHistory(int modelId, string? position = null)
    {
        var query = _db.ModelHistoricalPredictions
            .Include(h => h.Player)
            .Where(h => h.ModelId == modelId);

        if (!string.IsNullOrEmpty(position))
            query = query.Where(h => h.Position == position);

        var rows = await query
            .OrderBy(h => h.TargetSeason)
            .ThenBy(h => h.PredictedPositionalRank)
            .Select(h => new
            {
                h.PlayerId,
                h.Player.FullName,
                h.Position,
                h.InputSeason,
                h.TargetSeason,
                h.PredictedPoints,
                h.PredictedPositionalRank,
                h.ActualPoints,
                h.ActualPositionalRank,
                h.RankDifference,
                h.IsSuccess,
                h.WasInTrainingSet
            })
            .ToListAsync();

        return Ok(rows);
    }

    // GET /api/projections/tiers?season=2026&position=RB&modelId=4
    // Tier assignments from the tier_clustering notebook. If modelId is
    // omitted, falls back to the most recently trained model — same
    // pattern as GetDraftRankings.
    [HttpGet("tiers")]
    public async Task<IActionResult> GetTiers(int season, string? position = null, int? modelId = null)
    {
        var targetModelId = modelId;
        if (targetModelId is null)
        {
            targetModelId = await _db.PlayerTiers
                .Where(t => t.Season == season)
                .OrderByDescending(t => t.ModelId)
                .Select(t => (int?)t.ModelId)
                .FirstOrDefaultAsync();
        }

        if (targetModelId is null)
            return Ok(Array.Empty<object>());

        var query = _db.PlayerTiers
            .Include(t => t.Player)
            .Where(t => t.Season == season && t.ModelId == targetModelId);

        if (!string.IsNullOrEmpty(position))
            query = query.Where(t => t.Position == position);

        var rows = await query
            .OrderBy(t => t.Position)
            .ThenBy(t => t.PositionalRank)
            .Select(t => new
            {
                t.PlayerId,
                t.Player.FullName,
                t.Player.Team,
                t.Position,
                t.ProjectedPoints,
                t.PositionalRank,
                t.Tier,
                t.GapToNext
            })
            .ToListAsync();

        return Ok(rows);
    }
}
