import { useEffect, useState } from "react";
import type { PlayerProjection, DraftRanking, DraftModel, Position } from "./types";
import { getProjections, getDraftRankings, getDraftModels } from "./api/client";
import { WeekSelector } from "./components/WeekSelector";
import { ProjectionsTable } from "./components/ProjectionsTable";
import { DraftRankingsTable } from "./components/DraftRankingsTable";

type View = "weekly" | "draft";

export default function App() {
  const [view, setView] = useState<View>("draft");

  // Weekly projections state
  const [season, setSeason] = useState(2026);
  const [week, setWeek] = useState(1);
  const [position, setPosition] = useState<Position | "">("");
  const [projections, setProjections] = useState<PlayerProjection[]>([]);

  // Draft rankings state
  const [draftSeason, setDraftSeason] = useState(2026);
  const [draftPosition, setDraftPosition] = useState<Position | "">("");
  const [models, setModels] = useState<DraftModel[]>([]);
  const [draftModelId, setDraftModelId] = useState<number | null>(null);
  const [rankings, setRankings] = useState<DraftRanking[]>([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Weekly projections fetch
  useEffect(() => {
    if (view !== "weekly") return;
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
  }, [view, season, week, position]);

  // Fetch the list of available models whenever the draft season changes.
  // Defaults selection to the most recently trained one (backend returns
  // them ordered newest-first).
  useEffect(() => {
    if (view !== "draft") return;
    let cancelled = false;

    getDraftModels(draftSeason)
      .then((data) => {
        if (cancelled) return;
        setModels(data);
        const stillValid = data.some((m) => m.modelId === draftModelId);
        if (!stillValid) {
          setDraftModelId(data[0]?.modelId ?? null);
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view, draftSeason]);

  // Draft rankings fetch — waits until a model is actually selected, so we
  // don't flash "latest" results before the dropdown's real value settles.
  useEffect(() => {
    if (view !== "draft" || draftModelId === null) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    getDraftRankings({ season: draftSeason, position: draftPosition || undefined, modelId: draftModelId })
      .then((data) => {
        if (!cancelled) setRankings(data);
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
  }, [view, draftSeason, draftPosition, draftModelId]);

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: "40px 24px" }}>
      <header style={{ marginBottom: 24 }}>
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
          {view === "draft" ? "Draft Rankings" : "Player Projections"}
        </h1>
      </header>

      <div style={{ display: "flex", gap: 8, marginBottom: 20 }}>
        <TabButton active={view === "draft"} onClick={() => setView("draft")}>
          Draft Rankings
        </TabButton>
        <TabButton active={view === "weekly"} onClick={() => setView("weekly")}>
          Weekly Projections
        </TabButton>
      </div>

      {view === "draft" ? (
        <DraftControls
          season={draftSeason}
          position={draftPosition}
          models={models}
          selectedModelId={draftModelId}
          onSeasonChange={setDraftSeason}
          onPositionChange={setDraftPosition}
          onModelChange={setDraftModelId}
        />
      ) : (
        <WeekSelector
          season={season}
          week={week}
          position={position}
          onSeasonChange={setSeason}
          onWeekChange={setWeek}
          onPositionChange={setPosition}
        />
      )}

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
          Couldn't load data: {error}
        </div>
      )}

      {loading ? (
        <div style={{ padding: 48, textAlign: "center", color: "var(--text-dim)" }}>
          Loading…
        </div>
      ) : (
        !error &&
        (view === "draft" ? (
          <DraftRankingsTable rankings={rankings} />
        ) : (
          <ProjectionsTable projections={projections} />
        ))
      )}
    </div>
  );
}

function TabButton({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      onClick={onClick}
      style={{
        padding: "8px 16px",
        fontFamily: "var(--font-display)",
        fontSize: 13,
        fontWeight: 600,
        letterSpacing: "0.02em",
        textTransform: "uppercase",
        background: active ? "var(--accent-dim)" : "var(--panel)",
        color: active ? "var(--text)" : "var(--text-dim)",
        border: `1px solid ${active ? "var(--accent)" : "var(--border)"}`,
        borderRadius: 4,
        cursor: "pointer",
      }}
    >
      {children}
    </button>
  );
}

function DraftControls({
  season,
  position,
  models,
  selectedModelId,
  onSeasonChange,
  onPositionChange,
  onModelChange,
}: {
  season: number;
  position: Position | "";
  models: DraftModel[];
  selectedModelId: number | null;
  onSeasonChange: (season: number) => void;
  onPositionChange: (position: Position | "") => void;
  onModelChange: (modelId: number) => void;
}) {
  const POSITIONS: Position[] = ["QB", "RB", "WR", "TE", "K", "DEF"];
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

  return (
    <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 20, flexWrap: "wrap" }}>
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

      <label style={{ ...labelStyle, minWidth: 220 }}>
        Model
        <select
          value={selectedModelId ?? ""}
          onChange={(e) => onModelChange(Number(e.target.value))}
          style={{ ...inputStyle, width: "100%" }}
          disabled={models.length === 0}
        >
          {models.length === 0 && <option value="">No models yet</option>}
          {models.map((m) => (
            <option key={m.modelId} value={m.modelId}>
              {m.modelName} — {m.modelVersion} (#{m.modelId})
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}
