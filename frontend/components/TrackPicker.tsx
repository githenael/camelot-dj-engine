"use client";

import { useMemo, useState } from "react";
import type { Track } from "@/lib/types";
import { VinylTrack } from "@/components/VinylTrack";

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

      <div className="vinyl-grid">
        {filtered.length === 0 && (
          <p className="muted">No tracks. Import a library to get started.</p>
        )}
        {filtered.slice(0, 60).map((t) => (
          <VinylTrack
            key={t.id}
            track={t}
            active={active.has(t.id)}
            onClick={onSelect}
          />
        ))}
      </div>
    </div>
  );
}
