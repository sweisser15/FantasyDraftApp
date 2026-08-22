namespace FantasyFootball.Api.Models;

// Mirrors the PlayerADPSnapshot table populated by the Python ingestion
// service (see fantasy-ingestion/app/db_models.py). Only the fields the API
// actually needs are mapped — this project's DbContext was built before
// several tables existed and hasn't tracked every later addition.
public class PlayerADPSnapshot
{
    public long AdpSnapshotId { get; set; }
    public string PlayerId { get; set; } = null!;
    public int Season { get; set; }
    public string ScoringFormat { get; set; } = null!;
    public DateTime SnapshotDate { get; set; }
    public int? ExpertConsensusRank { get; set; }
    public int? BestRank { get; set; }
    public int? WorstRank { get; set; }
    public decimal? OwnershipPct { get; set; }
}
