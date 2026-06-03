"use client";

import type { Track } from "@/lib/types";
import { camelotColor, camelotGlow } from "@/lib/camelot";

export function VinylTrack({
  track,
  active = false,
  badge,
  onClick,
}: {
  track: Track;
  active?: boolean;
  badge?: string; // optional corner label, e.g. deck number
  onClick?: (t: Track) => void;
}) {
  const color = camelotColor(track.camelot);
  const glow = camelotGlow(track.camelot);

  return (
    <button
      type="button"
      className={`vinyl-cell ${active ? "active" : ""}`}
      style={
        {
          "--key-color": color,
          "--key-glow": glow,
        } as React.CSSProperties
      }
      onClick={() => onClick?.(track)}
      title={`${track.title}${track.artist ? ` — ${track.artist}` : ""}`}
    >
      <div className="vinyl">
        <div className="vinyl-sheen" />
        <div className="vinyl-label">
          <span className="vinyl-key">{track.camelot ?? "—"}</span>
          {track.bpm && <span className="vinyl-bpm">{Math.round(track.bpm)}</span>}
          <span className="vinyl-hole" />
        </div>
        {badge && <span className="vinyl-badge">{badge}</span>}
      </div>
      <div className="vinyl-meta">
        <div className="vinyl-title">{track.title}</div>
        <div className="vinyl-sub">{track.artist ?? "Unknown artist"}</div>
        <div className="vinyl-pills">
          {track.genre && <span className="pill">{track.genre}</span>}
          {track.energy && <span className="pill">E{track.energy}</span>}
        </div>
      </div>
    </button>
  );
}
