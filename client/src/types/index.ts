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
