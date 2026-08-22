namespace FantasyFootball.Api.Models;

public class MLModel
{
    public int ModelId { get; set; }
    public string ModelName { get; set; } = null!;
    public string ModelVersion { get; set; } = null!;
    public DateTime TrainedAt { get; set; }
    public string? Notes { get; set; }

    public ICollection<PlayerProjection> Projections { get; set; } = new List<PlayerProjection>();
}
