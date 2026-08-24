import type { PlayerTierRow, Position } from "../types";

interface TiersChartProps {
  tiers: PlayerTierRow[];
}

// Cycles through a fixed palette by tier number — tiers aren't tied to
// position semantics, so this is separate from the position-color system.
const TIER_COLORS = [
  "#5fbe6e", // 1 — green (best)
  "#63a0e0", // 2 — blue
  "#e0a458", // 3 — amber
  "#c77dd1", // 4 — violet
  "#e0725c", // 5 — rust
  "#8fa096", // 6 — grey
  "#4c9a5b", // 7 — repeat variants for tier counts beyond 6
  "#3d6f9c",
];

function colorForTier(tier: number): string {
  return TIER_COLORS[(tier - 1) % TIER_COLORS.length];
}

export function TiersChart({ tiers }: TiersChartProps) {
  if (tiers.length === 0) {
    return (
      <div
        style={{
          padding: "48px 24px",
          textAlign: "center",
          color: "var(--text-dim)",
          fontFamily: "var(--font-body)",
          fontSize: 14,
        }}
      >
        No tiers computed yet for this season/model. Run the tier_clustering
        notebook to generate them.
      </div>
    );
  }

  const positions = Array.from(new Set(tiers.map((t) => t.position))) as Position[];
  const maxPointsOverall = Math.max(...tiers.map((t) => t.projectedPoints));

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 32 }}>
      {positions.map((position) => {
        const positionRows = tiers
          .filter((t) => t.position === position)
          .sort((a, b) => a.positionalRank - b.positionalRank);

        return (
          <div key={position}>
            <div
              style={{
                fontFamily: "var(--font-display)",
                fontSize: 18,
                fontWeight: 600,
                marginBottom: 10,
                color: "var(--text)",
              }}
            >
              {position}
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
              {positionRows.map((row, i) => {
                const prevRow = positionRows[i - 1];
                const isNewTier = !prevRow || prevRow.tier !== row.tier;
                const barWidthPct = (row.projectedPoints / maxPointsOverall) * 100;
                const color = colorForTier(row.tier);

                return (
                  <div key={row.playerId}>
                    {isNewTier && (
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: 8,
                          margin: i === 0 ? "0 0 4px" : "14px 0 4px",
                        }}
                      >
                        <span
                          style={{
                            width: 10,
                            height: 10,
                            borderRadius: "50%",
                            background: color,
                            flexShrink: 0,
                          }}
                        />
                        <span
                          style={{
                            fontFamily: "var(--font-display)",
                            fontSize: 12,
                            fontWeight: 600,
                            letterSpacing: "0.04em",
                            textTransform: "uppercase",
                            color: "var(--text-dim)",
                          }}
                        >
                          Tier {row.tier}
                        </span>
                        {prevRow?.gapToNext != null && (
                          <span
                            style={{
                              fontFamily: "var(--font-mono)",
                              fontSize: 11,
                              color: "var(--warn)",
                            }}
                          >
                            ({prevRow.gapToNext.toFixed(1)} pt gap from Tier {prevRow.tier})
                          </span>
                        )}
                      </div>
                    )}

                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 10,
                        padding: "3px 0",
                      }}
                    >
                      <span
                        style={{
                          width: 28,
                          flexShrink: 0,
                          fontFamily: "var(--font-mono)",
                          fontSize: 12,
                          color: "var(--text-dim)",
                          textAlign: "right",
                        }}
                      >
                        {row.positionalRank}
                      </span>
                      <span
                        style={{
                          width: 150,
                          flexShrink: 0,
                          fontSize: 13,
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                        title={row.fullName}
                      >
                        {row.fullName}
                      </span>
                      <div
                        style={{
                          flex: 1,
                          height: 16,
                          background: "var(--panel)",
                          border: "1px solid var(--border)",
                          borderRadius: 3,
                          overflow: "hidden",
                        }}
                      >
                        <div
                          style={{
                            width: `${barWidthPct}%`,
                            height: "100%",
                            background: `color-mix(in srgb, ${color} 55%, transparent)`,
                            borderRight: `2px solid ${color}`,
                          }}
                        />
                      </div>
                      <span
                        style={{
                          width: 48,
                          flexShrink: 0,
                          fontFamily: "var(--font-mono)",
                          fontSize: 12,
                          color: "var(--text-dim)",
                          textAlign: "right",
                        }}
                      >
                        {row.projectedPoints.toFixed(1)}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );
}
