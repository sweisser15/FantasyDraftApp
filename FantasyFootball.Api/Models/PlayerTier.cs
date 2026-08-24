namespace FantasyFootball.Api.Models;

// Mirrors PlayerTiers (see fantasy-ingestion/app/db_models.py / migration_009).
// One snapshot per ModelId — the tier_clustering notebook's write-back.
public class PlayerTier
{
    public long TierAssignmentId { get; set; }
    public int ModelId { get; set; }
    public string PlayerId { get; set; } = null!;
    public string Position { get; set; } = null!;
    public int Season { get; set; }
    public decimal ProjectedPoints { get; set; }
    public int PositionalRank { get; set; }
    public int Tier { get; set; }
    public decimal? GapToNext { get; set; }
    public decimal DistanceThreshold { get; set; }

    public Player Player { get; set; } = null!;
}
