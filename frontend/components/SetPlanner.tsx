"use client";

import { useMemo, useState } from "react";
import { planSet } from "@/lib/api";
import type { EnergyCurve, SetPlanResponse, Track } from "@/lib/types";
import { ExportPanel } from "@/components/ExportPanel";

const CURVES: { value: EnergyCurve; label: string }[] = [
  { value: "build", label: "Build (ramp up)" },
  { value: "peak", label: "Peak time (rise & fall)" },
  { value: "wave", label: "Wave (ebb & flow)" },
  { value: "cooldown", label: "Cool down (wind down)" },
  { value: "steady", label: "Steady (hold the vibe)" },
];

export function SetPlanner({ tracks }: { tracks: Track[] }) {
  const libraryId = tracks[0]?.library_id ?? null;
  const genres = useMemo(
    () =>
      Array.from(new Set(tracks.map((t) => t.genre).filter(Boolean) as string[])).sort(),
    [tracks]
  );

  const [startGenre, setStartGenre] = useState("");
  const [endGenre, setEndGenre] = useState("");
  const [duration, setDuration] = useState(60);
  const [curve, setCurve] = useState<EnergyCurve>("build");
  const [plan, setPlan] = useState<SetPlanResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handlePlan() {
    if (libraryId === null) return;
    setLoading(true);
    setError(null);
    try {
      setPlan(
        await planSet({
          library_id: libraryId,
          start_genre: startGenre || undefined,
          end_genre: endGenre || undefined,
          duration_minutes: duration,
          curve,
        })
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not plan the set.");
    } finally {
      setLoading(false);
    }
  }

  if (libraryId === null) {
    return (
      <div>
        <h2 className="section-title">Set planner</h2>
        <div className="empty">Import a library to plan a set.</div>
      </div>
    );
  }

  return (
    <div>
      <h2 className="section-title">Set planner</h2>

      <div className="card" style={{ marginTop: 14 }}>
        <div className="plan-form">
          <label className="field">
            <span className="muted">Start genre</span>
            <select
              className="select"
              value={startGenre}
              onChange={(e) => setStartGenre(e.target.value)}
            >
              <option value="">Auto (lowest energy)</option>
              {genres.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span className="muted">End genre</span>
            <select
              className="select"
              value={endGenre}
              onChange={(e) => setEndGenre(e.target.value)}
            >
              <option value="">Any</option>
              {genres.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span className="muted">Duration (min)</span>
            <input
              className="input"
              type="number"
              min={5}
              max={600}
              value={duration}
              onChange={(e) => setDuration(Number(e.target.value))}
            />
          </label>
          <label className="field">
            <span className="muted">Energy curve</span>
            <select
              className="select"
              value={curve}
              onChange={(e) => setCurve(e.target.value as EnergyCurve)}
            >
              {CURVES.map((c) => (
                <option key={c.value} value={c.value}>
                  {c.label}
                </option>
              ))}
            </select>
          </label>
        </div>
        <button
          className="btn"
          style={{ marginTop: 14 }}
          onClick={handlePlan}
          disabled={loading}
        >
          {loading ? "Planning…" : "Plan set"}
        </button>
      </div>

      {error && <p className="error">{error}</p>}

      {plan && <PlanResult plan={plan} />}
    </div>
  );
}

function PlanResult({ plan }: { plan: SetPlanResponse }) {
  return (
    <div style={{ marginTop: 18 }}>
      <div className="mixstate">
        <div className="row" style={{ justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
          <div className="label">
            {plan.track_count} tracks · ~{plan.estimated_minutes} min ·{" "}
            {plan.curve} curve
          </div>
          <span className="muted">flow score {Math.round(plan.score * 100)}</span>
        </div>
        <EnergyChart plan={plan} />
        <ExportPanel
          trackIds={plan.steps.map((s) => s.track.id)}
          defaultName={`Camelot Set - ${plan.curve}`}
        />
      </div>

      <ol className="setlist">
        {plan.steps.map((step) => (
          <li key={step.track.id} className="setstep">
            <div className="setstep-no">{step.position}</div>
            <div className="setstep-body">
              <div className="track-title" style={{ fontSize: 14 }}>
                {step.track.title}
              </div>
              <div className="track-meta">
                <span>{step.track.artist ?? "Unknown artist"}</span>
                {step.track.bpm && (
                  <span className="pill">{Math.round(step.track.bpm)} BPM</span>
                )}
                {step.track.camelot && <span className="pill">{step.track.camelot}</span>}
                {step.track.genre && <span className="pill">{step.track.genre}</span>}
                <span className="pill">
                  E{step.track.energy ?? "?"} · target {step.target_energy}
                </span>
              </div>
              {step.transition && (
                <div className="muted setstep-reason">
                  ▸ {step.transition.reasons[0]}{" "}
                  <span style={{ opacity: 0.7 }}>
                    ({step.transition.confidence}% transition)
                  </span>
                </div>
              )}
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

function EnergyChart({ plan }: { plan: SetPlanResponse }) {
  const max = 10;
  return (
    <div className="energy-chart" title="Target energy across the set">
      {plan.steps.map((s) => (
        <div className="energy-col" key={s.track.id}>
          <div
            className="energy-bar"
            style={{ height: `${(s.target_energy / max) * 100}%` }}
          />
        </div>
      ))}
    </div>
  );
}
