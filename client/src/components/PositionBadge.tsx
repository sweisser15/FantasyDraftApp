import type { Position } from "../types";

const POSITION_COLORS: Record<Position, string> = {
  QB: "var(--pos-qb)",
  RB: "var(--pos-rb)",
  WR: "var(--pos-wr)",
  TE: "var(--pos-te)",
  K: "var(--pos-k)",
  DEF: "var(--pos-def)",
};

export function PositionBadge({ position }: { position: Position }) {
  const color = POSITION_COLORS[position];
  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        minWidth: 34,
        padding: "2px 6px",
        fontFamily: "var(--font-mono)",
        fontSize: 11,
        fontWeight: 500,
        letterSpacing: "0.02em",
        color,
        border: `1px solid ${color}`,
        borderRadius: 3,
        background: `color-mix(in srgb, ${color} 12%, transparent)`,
      }}
    >
      {position}
    </span>
  );
}
