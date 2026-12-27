"use client";

import { useState, type ReactNode } from "react";
import { planSet } from "@/lib/api";
import type { EnergyCurve, SetPlanResponse } from "@/lib/types";
import { facts } from "@/lib/facts";
import { keyColor } from "@/lib/camelot";
import { KeyBullet } from "@/components/KeyBullet";
import { ExportPanel } from "@/components/ExportPanel";

const CURVES: { value: EnergyCurve; label: string }[] = [
  { value: "build", label: "Build up" },
  { value: "peak", label: "Rise, then come down" },
  { value: "wave", label: "Up and down in waves" },
  { value: "cooldown", label: "Wind down" },
  { value: "steady", label: "Hold steady" },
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

export function SetPlanner({
  libraryId,
  children,
}: {
  libraryId: number | null;
  children: ReactNode; // the library panels, under the form
}) {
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
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not plan the set.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="columns">
      <div className="side">
        <section className="panel">
          <h2>Plan a set</h2>
          <div className="fields">
            <label>
              Vibe
              <select
                className="input"
                value={preset}
                onChange={(e) => applyPreset(e.target.value)}
              >
                <option value="any">Any tempo</option>
                {PRESETS.map((p) => (
                  <option key={p.key} value={p.key}>
                    {p.label} ({p.min} to {p.max} BPM)
                  </option>
                ))}
                {preset === "custom" && <option value="custom">My own range</option>}
              </select>
            </label>
            <label>
              Energy
              <select
                className="input"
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
            <label>
              Slowest BPM
              <input
                className="input"
                type="number"
                min={0}
                max={400}
                placeholder="Any"
                value={minBpm}
                onChange={(e) => editRange("min", e.target.value)}
              />
            </label>
            <label>
              Fastest BPM
              <input
                className="input"
                type="number"
                min={0}
                max={400}
                placeholder="Any"
                value={maxBpm}
                onChange={(e) => editRange("max", e.target.value)}
              />
            </label>
            <label>
              Minutes
              <input
                className="input"
                type="number"
                min={5}
                max={600}
                value={duration}
                onChange={(e) => setDuration(Number(e.target.value))}
              />
            </label>
          </div>
          <button
            type="button"
            className="go"
            onClick={handlePlan}
            disabled={loading || libraryId === null}
          >
            {loading ? "Planning…" : "Plan the set"}
          </button>
          {error && <p className="error">{error}</p>}
        </section>
        {children}
      </div>

      {plan ? (
        <PlanResult plan={plan} />
      ) : (
        <section className="panel">
          <h2>Your set</h2>
          <p className="soft">
            {libraryId === null
              ? "Add a library first."
              : "Plan a set and it shows up here, track by track."}
          </p>
        </section>
      )}
    </div>
  );
}

/** The set as one line, with a stop for every track. */
function PlanResult({ plan }: { plan: SetPlanResponse }) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h2>
          {plan.track_count} tracks, about {Math.round(plan.estimated_minutes)} minutes
        </h2>
        <p className="score">
          <b>{Math.round(plan.score * 100)}</b> flow
        </p>
      </div>

      <div className="energy" role="img" aria-label="Energy across the set">
        {plan.steps.map((s) => (
          <span
            key={s.track.id}
            style={{
              height: `${(s.target_energy / 10) * 100}%`,
              background: keyColor(s.track.camelot).color,
            }}
          />
        ))}
      </div>

      <ol className="route set">
        {plan.steps.map((step) => (
          <li
            key={step.track.id}
            className="stop"
            style={
              { "--line": keyColor(step.track.camelot).color } as React.CSSProperties
            }
          >
            <KeyBullet
              camelot={step.track.camelot}
              title={step.track.musical_key ?? undefined}
            />
            {step.transition && (
              <p className="via">
                {step.transition.reasons[0]} {step.transition.confidence} confidence.
              </p>
            )}
            <h3>
              {step.position}. {step.track.title}
            </h3>
            <p className="who">{step.track.artist ?? "Unknown artist"}</p>
            <p className="who">{facts(step.track)}</p>
          </li>
        ))}
      </ol>

      <ExportPanel
        trackIds={plan.steps.map((s) => s.track.id)}
        defaultName={`Camelot Set - ${plan.curve}`}
      />
    </section>
  );
}
