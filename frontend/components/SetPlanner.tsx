"use client";

import { useState } from "react";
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

// Vibe presets are BPM-range shortcuts: library genre tags are unreliable, so
// the tempo band is the dependable lever. Picking a vibe fills the range; the
// range stays editable for fine-tuning.
type Preset = { key: string; label: string; min: number; max: number };
const PRESETS: Preset[] = [
  { key: "hiphop", label: "Hip-hop", min: 60, max: 80 },
  { key: "rnb", label: "R&B / Slow jams", min: 60, max: 85 },
  { key: "afrobeats", label: "Afrobeats", min: 80, max: 99 },
  { key: "dancehall", label: "Dancehall", min: 90, max: 105 },
  { key: "reggaeton", label: "Reggaeton", min: 90, max: 100 },
  { key: "amapiano", label: "Amapiano", min: 110, max: 120 },
  { key: "afrohouse", label: "Afro house", min: 115, max: 125 },
  { key: "house", label: "House", min: 120, max: 128 },
  { key: "techno", label: "Techno", min: 125, max: 140 },
  { key: "dnb", label: "Drum & bass", min: 165, max: 175 },
];

export function SetPlanner({ tracks }: { tracks: Track[] }) {
  const libraryId = tracks[0]?.library_id ?? null;

  const [preset, setPreset] = useState("any");
  const [minBpm, setMinBpm] = useState<string>("");
  const [maxBpm, setMaxBpm] = useState<string>("");
  const [duration, setDuration] = useState(60);
  const [curve, setCurve] = useState<EnergyCurve>("build");
  const [plan, setPlan] = useState<SetPlanResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function applyPreset(key: string) {
    setPreset(key);
    const p = PRESETS.find((x) => x.key === key);
    if (p) {
      setMinBpm(String(p.min));
      setMaxBpm(String(p.max));
    } else if (key === "any") {
      setMinBpm("");
      setMaxBpm("");
    }
  }

  // Editing the range by hand means we're no longer on a named preset.
  function editRange(which: "min" | "max", value: string) {
    if (which === "min") setMinBpm(value);
    else setMaxBpm(value);
    setPreset("custom");
  }

  async function handlePlan() {
    if (libraryId === null) return;
    setLoading(true);
    setError(null);
    try {
      const min = minBpm ? Number(minBpm) : undefined;
      const max = maxBpm ? Number(maxBpm) : undefined;
      setPlan(
        await planSet({
          library_id: libraryId,
          min_bpm: Number.isFinite(min) ? min : undefined,
          max_bpm: Number.isFinite(max) ? max : undefined,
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
            <span className="muted">Vibe</span>
            <select
              className="select"
              value={preset}
              onChange={(e) => applyPreset(e.target.value)}
            >
              <option value="any">Any tempo</option>
              {PRESETS.map((p) => (
                <option key={p.key} value={p.key}>
                  {p.label} ({p.min}–{p.max})
                </option>
              ))}
              {preset === "custom" && <option value="custom">Custom range</option>}
            </select>
          </label>
          <label className="field">
            <span className="muted">Min BPM</span>
            <input
              className="input"
              type="number"
              min={0}
              max={400}
              placeholder="any"
              value={minBpm}
              onChange={(e) => editRange("min", e.target.value)}
            />
          </label>
          <label className="field">
            <span className="muted">Max BPM</span>
            <input
              className="input"
              type="number"
              min={0}
              max={400}
              placeholder="any"
              value={maxBpm}
              onChange={(e) => editRange("max", e.target.value)}
            />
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
