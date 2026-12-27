"use client";

import type { Intent } from "@/lib/types";

const OPTIONS: { value: "" | Intent; label: string }[] = [
  { value: "", label: "keep it balanced" },
  { value: "build_energy", label: "build energy" },
  { value: "maintain_vibe", label: "keep the vibe" },
  { value: "switch_genres", label: "switch genres" },
  { value: "cool_down", label: "cool down" },
];

export function IntentSelector({
  value,
  onChange,
}: {
  value: Intent | "";
  onChange: (intent: Intent | "") => void;
}) {
  return (
    <div className="inline">
      <label htmlFor="intent">I want to</label>
      <select
        id="intent"
        className="input"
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
