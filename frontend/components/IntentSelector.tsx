"use client";

import type { Intent } from "@/lib/types";

const OPTIONS: { value: "" | Intent; label: string }[] = [
  { value: "", label: "Balanced (default)" },
  { value: "build_energy", label: "Build energy" },
  { value: "maintain_vibe", label: "Maintain vibe" },
  { value: "switch_genres", label: "Switch genres" },
  { value: "cool_down", label: "Cool down" },
];

export function IntentSelector({
  value,
  onChange,
}: {
  value: Intent | "";
  onChange: (intent: Intent | "") => void;
}) {
  return (
    <div className="row" style={{ gap: 8 }}>
      <label className="muted" htmlFor="intent">
        Intent
      </label>
      <select
        id="intent"
        className="select"
        style={{ maxWidth: 220 }}
        value={value}
        onChange={(e) => onChange(e.target.value as Intent | "")}
      >
        {OPTIONS.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </div>
  );
}
