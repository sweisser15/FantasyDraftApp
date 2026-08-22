import { useEffect, useState } from "react";
import type { PlayerProjection, Position } from "./types";
import { getProjections } from "./api/client";
import { WeekSelector } from "./components/WeekSelector";
import { ProjectionsTable } from "./components/ProjectionsTable";

export default function App() {
  const [season, setSeason] = useState(2026);
  const [week, setWeek] = useState(1);
  const [position, setPosition] = useState<Position | "">("");
  const [projections, setProjections] = useState<PlayerProjection[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    getProjections({ season, week, position: position || undefined })
      .then((data) => {
        if (!cancelled) setProjections(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [season, week, position]);

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: "40px 24px" }}>
      <header style={{ marginBottom: 32 }}>
        <div
          style={{
            fontFamily: "var(--font-display)",
            fontSize: 13,
            letterSpacing: "0.12em",
            textTransform: "uppercase",
            color: "var(--accent)",
            marginBottom: 4,
          }}
        >
          DraftApp
        </div>
        <h1
          style={{
            fontFamily: "var(--font-display)",
            fontWeight: 600,
            fontSize: 36,
            margin: 0,
            letterSpacing: "0.01em",
          }}
        >
          Player Projections
        </h1>
      </header>

      <WeekSelector
        season={season}
        week={week}
        position={position}
        onSeasonChange={setSeason}
        onWeekChange={setWeek}
        onPositionChange={setPosition}
      />

      {error && (
        <div
          style={{
            padding: 16,
            marginBottom: 16,
            background: "color-mix(in srgb, var(--warn) 12%, transparent)",
            border: "1px solid var(--warn)",
            borderRadius: 6,
            color: "var(--warn)",
            fontSize: 14,
          }}
        >
          Couldn't load projections: {error}
        </div>
      )}

      {loading ? (
        <div style={{ padding: 48, textAlign: "center", color: "var(--text-dim)" }}>
          Loading projections…
        </div>
      ) : (
        !error && <ProjectionsTable projections={projections} />
      )}
    </div>
  );
}
