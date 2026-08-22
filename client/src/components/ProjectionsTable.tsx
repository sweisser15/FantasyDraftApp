import type { PlayerProjection } from "../types";
import { PositionBadge } from "./PositionBadge";

interface ProjectionsTableProps {
  projections: PlayerProjection[];
}

export function ProjectionsTable({ projections }: ProjectionsTableProps) {
  if (projections.length === 0) {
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
        No projections yet for this week. Run the ingestion job, then generate
        projections from the trained model.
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
          <th style={{ ...styles.th, textAlign: "right", width: 120 }}>Range</th>
        </tr>
      </thead>
      <tbody>
        {projections.map((p, i) => (
          <tr key={p.playerId} style={i % 2 === 1 ? { background: "var(--panel-alt)" } : undefined}>
            <td style={{ ...styles.td, ...styles.mono, color: "var(--text-dim)" }}>{i + 1}</td>
            <td style={styles.td}>{p.fullName}</td>
            <td style={styles.td}>
              <PositionBadge position={p.position} />
            </td>
            <td style={{ ...styles.td, ...styles.mono, color: "var(--text-dim)" }}>
              {p.team ?? "—"}
            </td>
            <td style={{ ...styles.td, ...styles.mono, textAlign: "right", fontWeight: 500 }}>
              {p.projectedPoints.toFixed(1)}
            </td>
            <td style={{ ...styles.td, ...styles.mono, textAlign: "right", color: "var(--text-dim)" }}>
              {p.confidenceLow != null && p.confidenceHigh != null
                ? `${p.confidenceLow.toFixed(1)}–${p.confidenceHigh.toFixed(1)}`
                : "—"}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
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
