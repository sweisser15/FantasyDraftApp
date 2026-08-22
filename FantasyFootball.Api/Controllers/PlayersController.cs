using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using FantasyFootball.Api.Data;

namespace FantasyFootball.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class PlayersController : ControllerBase
{
    private readonly FantasyDbContext _db;

    public PlayersController(FantasyDbContext db) => _db = db;

    // GET /api/players?position=WR&team=DAL
    [HttpGet]
    public async Task<IActionResult> GetPlayers(string? position = null, string? team = null)
    {
        var query = _db.Players.AsQueryable();

        if (!string.IsNullOrEmpty(position))
            query = query.Where(p => p.Position == position);

        if (!string.IsNullOrEmpty(team))
            query = query.Where(p => p.Team == team);

        var results = await query
            .OrderBy(p => p.FullName)
            .ToListAsync();

        return Ok(results);
    }

    // GET /api/players/{id}
    [HttpGet("{id}")]
    public async Task<IActionResult> GetPlayerById(string id)
    {
        var player = await _db.Players.FindAsync(id);
        return player is null ? NotFound() : Ok(player);
    }
}
