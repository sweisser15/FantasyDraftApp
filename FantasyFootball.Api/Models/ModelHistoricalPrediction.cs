namespace FantasyFootball.Api.Models;

// Mirrors ModelHistoricalPredictions (see fantasy-ingestion/app/db_models.py
// and migration_008). Retrospective predictions: a trained model applied to
// a past season's input data, compared against what actually happened.
public class ModelHistoricalPrediction
{
    public long HistoricalPredictionId { get; set; }
    public int ModelId { get; set; }
    public string PlayerId { get; set; } = null!;
    public string Position { get; set; } = null!;
    public int InputSeason { get; set; }
    public int TargetSeason { get; set; }
    public decimal PredictedPoints { get; set; }
    public int PredictedPositionalRank { get; set; }
    public decimal? ActualPoints { get; set; }
    public int? ActualPositionalRank { get; set; }
    public int? RankDifference { get; set; }
    public bool? IsSuccess { get; set; }
    public bool WasInTrainingSet { get; set; }

    public Player Player { get; set; } = null!;
}
