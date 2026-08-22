import type { Position } from "../types";

const POSITIONS: Position[] = ["QB", "RB", "WR", "TE", "K", "DEF"];

interface WeekSelectorProps {
  season: number;
  week: number;
  position: Position | "";
  onSeasonChange: (season: number) => void;
  onWeekChange: (week: number) => void;
  onPositionChange: (position: Position | "") => void;
}

export function WeekSelector({
  season,
  week,
  position,
  onSeasonChange,
  onWeekChange,
  onPositionChange,
}: WeekSelectorProps) {
  return (
    <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 20 }}>
      <label style={labelStyle}>
        Season
        <input
          type="number"
          value={season}
          onChange={(e) => onSeasonChange(Number(e.target.value))}
          style={inputStyle}
        />
      </label>

      <label style={labelStyle}>
        Week
        <input
          type="number"
          min={1}
          max={18}
          value={week}
          onChange={(e) => onWeekChange(Number(e.target.value))}
          style={inputStyle}
        />
      </label>

      <label style={labelStyle}>
        Position
        <select
          value={position}
          onChange={(e) => onPositionChange(e.target.value as Position | "")}
          style={inputStyle}
        >
          <option value="">All</option>
          {POSITIONS.map((pos) => (
            <option key={pos} value={pos}>
              {pos}
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}

const labelStyle: React.CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: 4,
  fontFamily: "var(--font-body)",
  fontSize: 12,
  color: "var(--text-dim)",
  textTransform: "uppercase",
  letterSpacing: "0.04em",
};

const inputStyle: React.CSSProperties = {
  background: "var(--panel)",
  border: "1px solid var(--border)",
  borderRadius: 4,
  color: "var(--text)",
  padding: "6px 10px",
  fontFamily: "var(--font-mono)",
  fontSize: 14,
  width: 90,
};
