import type { ModelHistoryRow } from "../types";
import { PositionBadge } from "./PositionBadge";

interface ModelHistoryTableProps {
  rows: ModelHistoryRow[];
}

export function ModelHistoryTable({ rows }: ModelHistoryTableProps) {
  if (rows.length === 0) {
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
        No historical validation data yet for this model. Run Step 7 in the
        training notebook to generate it.
      </div>
    );
  }

  const seasons = Array.from(new Set(rows.map((r) => r.targetSeason))).sort((a, b) => b - a);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
      {seasons.map((season) => {
        const seasonRows = rows
          .filter((r) => r.targetSeason === season)
          .sort((a, b) => a.predictedPositionalRank - b.predictedPositionalRank);

        const successCount = seasonRows.filter((r) => r.isSuccess).length;
        const successRate = seasonRows.length > 0 ? (successCount / seasonRows.length) * 100 : 0;
        const outOfSample = seasonRows.some((r) => !r.wasInTrainingSet);

        return (
          <div key={season}>
            <div
              style={{
                display: "flex",
                alignItems: "baseline",
                gap: 10,
                marginBottom: 8,
                fontFamily: "var(--font-display)",
              }}
            >
              <span style={{ fontSize: 18, fontWeight: 600 }}>{season}</span>
              <span style={{ fontSize: 13, color: "var(--text-dim)" }}>
                {successCount}/{seasonRows.length} within 15 ranks ({successRate.toFixed(0)}%)
              </span>
              {!outOfSample && (
                <span
                  style={{
                    fontSize: 11,
                    color: "var(--warn)",
                    border: "1px solid var(--warn)",
                    borderRadius: 3,
                    padding: "1px 6px",
                    textTransform: "uppercase",
                    letterSpacing: "0.03em",
                  }}
                >
                  In-sample — model trained on this season
                </span>
              )}
            </div>

            <table style={styles.table}>
              <thead>
                <tr>
                  <th style={{ ...styles.th, textAlign: "left", width: 40 }}></th>
                  <th style={{ ...styles.th, textAlign: "left" }}>Player</th>
                  <th style={{ ...styles.th, textAlign: "left", width: 60 }}>Pos</th>
                  <th style={{ ...styles.th, textAlign: "right", width: 110 }}>Predicted</th>
                  <th style={{ ...styles.th, textAlign: "right", width: 90 }}>Actual</th>
                  <th style={{ ...styles.th, textAlign: "right", width: 70 }}>Diff</th>
                </tr>
              </thead>
              <tbody>
                {seasonRows.map((r, i) => (
                  <tr key={r.playerId} style={i % 2 === 1 ? { background: "var(--panel-alt)" } : undefined}>
                    <td style={{ ...styles.td, textAlign: "center" }}>
                      <SuccessBadge isSuccess={r.isSuccess} />
                    </td>
                    <td style={styles.td}>{r.fullName}</td>
                    <td style={styles.td}>
                      <PositionBadge position={r.position} />
                    </td>
                    <td style={{ ...styles.td, ...styles.mono, textAlign: "right" }}>
                      #{r.predictedPositionalRank}
                    </td>
                    <td style={{ ...styles.td, ...styles.mono, textAlign: "right", color: "var(--text-dim)" }}>
                      {r.actualPositionalRank !== null ? `#${r.actualPositionalRank}` : "—"}
                    </td>
                    <td
                      style={{
                        ...styles.td,
                        ...styles.mono,
                        textAlign: "right",
                        color: r.isSuccess ? "var(--accent)" : "var(--warn)",
                      }}
                    >
                      {r.rankDifference !== null ? r.rankDifference : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      })}
    </div>
  );
}

function SuccessBadge({ isSuccess }: { isSuccess: boolean | null }) {
  if (isSuccess === null) {
    return <span style={{ color: "var(--text-dim)" }}>—</span>;
  }
  return (
    <span
      title={isSuccess ? "Within 15 ranks — success" : "More than 15 ranks off — miss"}
      style={{
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        width: 20,
        height: 20,
        borderRadius: "50%",
        fontSize: 12,
        fontWeight: 700,
        color: isSuccess ? "var(--accent)" : "var(--warn)",
        background: isSuccess
          ? "color-mix(in srgb, var(--accent) 15%, transparent)"
          : "color-mix(in srgb, var(--warn) 15%, transparent)",
      }}
    >
      {isSuccess ? "✓" : "✕"}
    </span>
  );
}

const styles: Record<string, React.CSSProperties> = {
  table: {
    width: "100%",
    borderCollapse: "collapse",
    background: "var(--panel)",
    border: "1px solid var(--border)",
    borderRadius: 6,
    overflow: "hidden",
  },
  th: {
    padding: "8px 14px",
    fontFamily: "var(--font-display)",
    fontSize: 12,
    fontWeight: 600,
    letterSpacing: "0.04em",
    textTransform: "uppercase",
    color: "var(--text-dim)",
    borderBottom: "1px solid var(--border)",
  },
  td: {
    padding: "8px 14px",
    fontSize: 13,
    borderBottom: "1px solid var(--border)",
  },
  mono: {
    fontFamily: "var(--font-mono)",
  },
};
