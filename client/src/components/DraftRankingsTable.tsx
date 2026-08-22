import type { DraftRanking } from "../types";
import { PositionBadge } from "./PositionBadge";

interface DraftRankingsTableProps {
  rankings: DraftRanking[];
}

export function DraftRankingsTable({ rankings }: DraftRankingsTableProps) {
  if (rankings.length === 0) {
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
        No draft rankings yet for this season. Run the ML notebook's write-back
        cell to generate them.
      </div>
    );
  }

  return (
    <table style={styles.table}>
      <thead>
        <tr>
          <th style={{ ...styles.th, textAlign: "left", width: 44 }}>#</th>
          <th style={{ ...styles.th, textAlign: "left" }}>Player</th>
          <th style={{ ...styles.th, textAlign: "left", width: 60 }}>Pos</th>
          <th style={{ ...styles.th, textAlign: "left", width: 60 }}>Team</th>
          <th style={{ ...styles.th, textAlign: "right", width: 100 }}>Proj. Pts</th>
          <th style={{ ...styles.th, textAlign: "right", width: 70 }}>ECR</th>
          <th style={{ ...styles.th, textAlign: "right", width: 90 }}>Value</th>
        </tr>
      </thead>
      <tbody>
        {rankings.map((r, i) => (
          <tr key={r.playerId} style={i % 2 === 1 ? { background: "var(--panel-alt)" } : undefined}>
            <td style={{ ...styles.td, ...styles.mono, color: "var(--text-dim)" }}>{r.modelRank}</td>
            <td style={styles.td}>{r.fullName}</td>
            <td style={styles.td}>
              <PositionBadge position={r.position} />
            </td>
            <td style={{ ...styles.td, ...styles.mono, color: "var(--text-dim)" }}>
              {r.team ?? "—"}
            </td>
            <td style={{ ...styles.td, ...styles.mono, textAlign: "right", fontWeight: 500 }}>
              {r.projectedPoints.toFixed(1)}
            </td>
            <td style={{ ...styles.td, ...styles.mono, textAlign: "right", color: "var(--text-dim)" }}>
              {r.expertConsensusRank ?? "—"}
            </td>
            <td style={{ ...styles.td, ...styles.mono, textAlign: "right", fontWeight: 500, ...valueStyle(r.valueVsECR) }}>
              {formatValue(r.valueVsECR)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// Positive = model likes this player more than the market (value pick).
// Negative = market likes them more than the model does (fade).
function formatValue(value: number | null): string {
  if (value === null) return "—";
  return value > 0 ? `+${value}` : String(value);
}

function valueStyle(value: number | null): React.CSSProperties {
  if (value === null) return {};
  if (value >= 15) return { color: "var(--accent)" };
  if (value <= -15) return { color: "var(--warn)" };
  return {};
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
    padding: "10px 16px",
    fontFamily: "var(--font-display)",
    fontSize: 13,
    fontWeight: 600,
    letterSpacing: "0.04em",
    textTransform: "uppercase",
    color: "var(--text-dim)",
    borderBottom: "1px solid var(--border)",
  },
  td: {
    padding: "10px 16px",
    fontSize: 14,
    borderBottom: "1px solid var(--border)",
  },
  mono: {
    fontFamily: "var(--font-mono)",
  },
};
