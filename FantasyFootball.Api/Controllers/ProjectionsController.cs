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
}
