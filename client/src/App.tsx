import { useEffect, useMemo, useState } from "react";
import type { PlayerProjection, DraftRanking, DraftModel, ModelHistoryRow, PlayerTierRow, Position } from "./types";
import { getProjections, getDraftRankings, getDraftModels, getModelHistory, getTiers } from "./api/client";
import { WeekSelector } from "./components/WeekSelector";
import { ProjectionsTable } from "./components/ProjectionsTable";
import { DraftRankingsTable } from "./components/DraftRankingsTable";
import { ModelHistoryTable } from "./components/ModelHistoryTable";
import { TiersChart } from "./components/TiersChart";

type View = "weekly" | "draft" | "tiers";

export default function App() {
  const [view, setView] = useState<View>("draft");

  // Weekly projections state
  const [season, setSeason] = useState(2026);
  const [week, setWeek] = useState(1);
  const [position, setPosition] = useState<Position | "">("");
  const [projections, setProjections] = useState<PlayerProjection[]>([]);

  // Shared state across Draft Rankings + Tiers (same underlying model/season/position context)
  const [draftSeason, setDraftSeason] = useState(2026);
  const [draftPosition, setDraftPosition] = useState<Position | "">("");
  const [models, setModels] = useState<DraftModel[]>([]);
  const [draftModelId, setDraftModelId] = useState<number | null>(null);
  const [rankings, setRankings] = useState<DraftRanking[]>([]);
  const [history, setHistory] = useState<ModelHistoryRow[]>([]);
  const [tiers, setTiers] = useState<PlayerTierRow[]>([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Whether the selected season has historical (predicted-vs-actual) data —
  // if so, that's what Draft Rankings shows; otherwise it's the live
  // projection year. No separate tab needed for this — the Season field
  // itself drives which view shows.
  const seasonsWithHistory = useMemo(() => new Set(history.map((r) => r.targetSeason)), [history]);
  const isHistoricalSeason = seasonsWithHistory.has(draftSeason);

  const usesDraftControls = view === "draft" || view === "tiers";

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

  // Fetch the list of available models once when entering draft/tiers views.
  useEffect(() => {
    if (!usesDraftControls) return;
    let cancelled = false;

    getDraftModels()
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
  }, [usesDraftControls]);

  // Fetch the selected model's full history (covers every past season) —
  // used both to decide Draft Rankings' current-vs-historical view, and
  // fetched regardless so switching to Draft Rankings later is instant.
  useEffect(() => {
    if (!usesDraftControls || draftModelId === null) return;
    let cancelled = false;

    getModelHistory(draftModelId, draftPosition || undefined)
      .then((data) => {
        if (!cancelled) setHistory(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      });

    return () => {
      cancelled = true;
    };
  }, [usesDraftControls, draftModelId, draftPosition]);

  // Draft rankings fetch — only needed on the Draft Rankings tab, and only
  // when the selected season has no historical data (i.e. it's the live year).
  useEffect(() => {
    if (view !== "draft" || draftModelId === null || isHistoricalSeason) return;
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
  }, [view, draftSeason, draftPosition, draftModelId, isHistoricalSeason]);

  // Tiers fetch
  useEffect(() => {
    if (view !== "tiers" || draftModelId === null) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    getTiers({ season: draftSeason, position: draftPosition || undefined, modelId: draftModelId })
      .then((data) => {
        if (!cancelled) setTiers(data);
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

  const historyForSelectedSeason = history.filter((r) => r.targetSeason === draftSeason);

  const title =
    view === "tiers"
      ? "Draft Tiers"
      : view === "draft"
      ? isHistoricalSeason
        ? "Historical Accuracy"
        : "Draft Rankings"
      : "Player Projections";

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
          {title}
        </h1>
      </header>

      <div style={{ display: "flex", gap: 8, marginBottom: 20 }}>
        <TabButton active={view === "draft"} onClick={() => setView("draft")}>
          Draft Rankings
        </TabButton>
        <TabButton active={view === "tiers"} onClick={() => setView("tiers")}>
          Tiers
        </TabButton>
        <TabButton active={view === "weekly"} onClick={() => setView("weekly")}>
          Weekly Projections
        </TabButton>
      </div>

      {usesDraftControls ? (
        <DraftControls
          season={draftSeason}
          position={draftPosition}
          models={models}
          selectedModelId={draftModelId}
          seasonsWithHistory={seasonsWithHistory}
          showHistoricalHint={view === "draft"}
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
        (view === "tiers" ? (
          <TiersChart tiers={tiers} />
        ) : view === "draft" ? (
          isHistoricalSeason ? (
            <ModelHistoryTable rows={historyForSelectedSeason} />
          ) : (
            <DraftRankingsTable rankings={rankings} />
          )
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
  seasonsWithHistory,
  showHistoricalHint,
  onSeasonChange,
  onPositionChange,
  onModelChange,
}: {
  season: number;
  position: Position | "";
  models: DraftModel[];
  selectedModelId: number | null;
  seasonsWithHistory: Set<number>;
  showHistoricalHint: boolean;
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

  const isHistorical = seasonsWithHistory.has(season);
  const sortedHistoricalSeasons = Array.from(seasonsWithHistory).sort((a, b) => b - a);

  return (
    <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 20, flexWrap: "wrap" }}>
      <label style={labelStyle}>
        Season
        <input
          type="number"
          value={season}
          onChange={(e) => onSeasonChange(Number(e.target.value))}
          style={{
            ...inputStyle,
            borderColor: showHistoricalHint && isHistorical ? "var(--warn)" : "var(--border)",
          }}
          list="draft-seasons-with-history"
        />
        <datalist id="draft-seasons-with-history">
          {sortedHistoricalSeasons.map((s) => (
            <option key={s} value={s} />
          ))}
        </datalist>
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

      {showHistoricalHint && isHistorical && (
        <span
          style={{
            fontSize: 12,
            color: "var(--warn)",
            border: "1px solid var(--warn)",
            borderRadius: 4,
            padding: "4px 10px",
            fontFamily: "var(--font-body)",
          }}
        >
          Showing historical accuracy for {season}
        </span>
      )}
    </div>
  );
}
