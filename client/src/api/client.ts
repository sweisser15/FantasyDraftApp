import type { PlayerProjection, Player, Position } from "../types";

// In dev, Vite's proxy (see vite.config.ts) forwards this to the ASP.NET API.
// In production, set VITE_API_BASE_URL to the deployed API's origin.
const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`);
  if (!response.ok) {
    throw new Error(`Request to ${path} failed: ${response.status} ${response.statusText}`);
  }
  return response.json() as Promise<T>;
}

export interface GetProjectionsParams {
  season: number;
  week: number;
  position?: Position;
}

export function getProjections({ season, week, position }: GetProjectionsParams): Promise<PlayerProjection[]> {
  const params = new URLSearchParams({ season: String(season), week: String(week) });
  if (position) params.set("position", position);
  return getJson<PlayerProjection[]>(`/api/projections?${params.toString()}`);
}

export interface GetPlayersParams {
  position?: Position;
  team?: string;
}

export function getPlayers({ position, team }: GetPlayersParams = {}): Promise<Player[]> {
  const params = new URLSearchParams();
  if (position) params.set("position", position);
  if (team) params.set("team", team);
  const query = params.toString();
  return getJson<Player[]>(`/api/players${query ? `?${query}` : ""}`);
}
