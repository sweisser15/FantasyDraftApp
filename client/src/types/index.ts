export type Position = "QB" | "RB" | "WR" | "TE" | "K" | "DEF";

// Matches the anonymous object shape returned by GET /api/projections
export interface PlayerProjection {
  playerId: string;
  fullName: string;
  position: Position;
  team: string | null;
  projectedPoints: number;
  confidenceLow: number | null;
  confidenceHigh: number | null;
}

// Matches the Player entity returned by GET /api/players
export interface Player {
  playerId: string;
  fullName: string;
  position: Position;
  team: string | null;
  status: string | null;
}

// Matches GET /api/projections/draft-rankings
export interface DraftRanking {
  modelRank: number;
  playerId: string;
  fullName: string;
  position: Position;
  team: string | null;
  projectedPoints: number;
  expertConsensusRank: number | null;
  valueVsECR: number | null;
}

// Matches GET /api/projections/draft-rankings/models
export interface DraftModel {
  modelId: number;
  modelName: string;
  modelVersion: string;
  trainedAt: string;
  notes: string | null;
}

// Matches GET /api/projections/draft-rankings/history
export interface ModelHistoryRow {
  playerId: string;
  fullName: string;
  position: Position;
  inputSeason: number;
  targetSeason: number;
  predictedPoints: number;
  predictedPositionalRank: number;
  actualPoints: number | null;
  actualPositionalRank: number | null;
  rankDifference: number | null;
  isSuccess: boolean | null;
  wasInTrainingSet: boolean;
}

// Matches GET /api/projections/tiers
export interface PlayerTierRow {
  playerId: string;
  fullName: string;
  team: string | null;
  position: Position;
  projectedPoints: number;
  positionalRank: number;
  tier: number;
  gapToNext: number | null;
}
