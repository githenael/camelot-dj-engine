"use client";

import { useMemo, useState } from "react";
import type { Track } from "@/lib/types";

function meta(t: Track): string[] {
  const parts: string[] = [];
  if (t.bpm) parts.push(`${Math.round(t.bpm)} BPM`);
  if (t.camelot) parts.push(t.camelot);
  if (t.genre) parts.push(t.genre);
  if (t.energy) parts.push(`E${t.energy}`);
  return parts;
}

export function TrackPicker({
  tracks,
  selectedId,
  onSelect,
  title = "2 · Now playing",
  activeIds,
}: {
  tracks: Track[];
  selectedId: number | null;
  onSelect: (t: Track) => void;
  title?: string;
  activeIds?: number[];
}) {
  const [query, setQuery] = useState("");
  const active = new Set(activeIds ?? (selectedId !== null ? [selectedId] : []));

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return tracks;
    return tracks.filter(
      (t) =>
        t.title.toLowerCase().includes(q) ||
        (t.artist ?? "").toLowerCase().includes(q)
    );
  }, [tracks, query]);

  return (
    <div className="card">
      <h2>{title}</h2>
      <input
        className="input"
        placeholder="Search by title or artist…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />

      <div className="track-list">
        {filtered.length === 0 && (
          <p className="muted">No tracks. Import a library to get started.</p>
        )}
        {filtered.map((t) => (
          <button
            key={t.id}
            className={`track-item ${active.has(t.id) ? "active" : ""}`}
            onClick={() => onSelect(t)}
          >
            <div className="track-title">{t.title}</div>
            <div className="track-meta">
              <span>{t.artist ?? "Unknown artist"}</span>
              {meta(t).map((m) => (
                <span key={m} className="pill">
                  {m}
                </span>
              ))}
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
