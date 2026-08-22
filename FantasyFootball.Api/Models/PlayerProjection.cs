namespace FantasyFootball.Api.Models;

public class PlayerProjection
{
    public long ProjectionId { get; set; }
    public string PlayerId { get; set; } = null!;
    public int ModelId { get; set; }
    public int Season { get; set; }
    public int Week { get; set; }
    public decimal ProjectedPoints { get; set; }
    public decimal? ConfidenceLow { get; set; }
    public decimal? ConfidenceHigh { get; set; }
    public DateTime GeneratedAt { get; set; }

    public Player Player { get; set; } = null!;
    public MLModel Model { get; set; } = null!;
}
