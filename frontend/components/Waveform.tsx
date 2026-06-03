"use client";

import { useMemo } from "react";

// A deterministic, music-ish faux waveform derived from the track id. Real
// waveform analysis would replace this once audio/sync data is available, but
// this gives each track a stable, recognizable shape (Rekordbox/Serato style).
export function Waveform({
  seed,
  bars = 56,
  className = "",
  color,
}: {
  seed: number;
  bars?: number;
  className?: string;
  color?: string;
}) {
  const heights = useMemo(() => {
    let s = (seed * 2654435761 + 12345) >>> 0;
    const out: number[] = [];
    for (let i = 0; i < bars; i++) {
      s = (s * 1664525 + 1013904223) >>> 0;
      const noise = (s >>> 9) / 0x7fffff; // 0..1
      // overlay a couple of slow envelopes so it reads as a track, not static
      const env =
        0.5 +
        0.3 * Math.sin((i / bars) * Math.PI * 4 + (seed % 11)) +
        0.2 * Math.sin((i / bars) * Math.PI * 9 + (seed % 5));
      out.push(Math.max(0.14, Math.min(1, 0.45 * noise + 0.6 * Math.abs(env))));
    }
    return out;
  }, [seed, bars]);

  return (
    <div className={`waveform ${className}`} aria-hidden="true">
      {heights.map((h, i) => (
        <span
          key={i}
          className="wave-bar"
          style={{
            height: `${Math.round(h * 100)}%`,
            ...(color ? { background: color } : {}),
          }}
        />
      ))}
    </div>
  );
}
