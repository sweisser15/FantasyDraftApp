namespace FantasyFootball.Api.Models;

public class Player
{
    public string PlayerId { get; set; } = null!;
    public string FullName { get; set; } = null!;
    public string Position { get; set; } = null!;
    public string? Team { get; set; }
    public string? Status { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime UpdatedAt { get; set; }

    public ICollection<WeeklyStat> WeeklyStats { get; set; } = new List<WeeklyStat>();
    public ICollection<PlayerProjection> Projections { get; set; } = new List<PlayerProjection>();
}
