"use client";

import { useMemo, useState } from "react";
import type { Track } from "@/lib/types";
import { facts } from "@/lib/facts";
import { KeyBullet } from "@/components/KeyBullet";

const SHOWN = 60;

export function TrackPicker({
  tracks,
  selectedId,
  onSelect,
}: {
  tracks: Track[];
  selectedId: number | null;
  onSelect: (t: Track) => void;
}) {
  const [query, setQuery] = useState("");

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
    <section className="panel">
      <h2>What&apos;s playing?</h2>
      <input
        className="input"
        placeholder="Search by title or artist"
        aria-label="Search your tracks"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />

      {filtered.length === 0 && <p className="soft">No tracks.</p>}
      <ul className="picker">
        {filtered.slice(0, SHOWN).map((t) => (
          <li key={t.id}>
            <button
              type="button"
              aria-pressed={t.id === selectedId}
              onClick={() => onSelect(t)}
            >
              <KeyBullet camelot={t.camelot} />
              <span>
                <b>{t.title}</b>
                <span className="who">{t.artist ?? "Unknown artist"}</span>
                <span className="who">{facts(t)}</span>
              </span>
            </button>
          </li>
        ))}
      </ul>
      {filtered.length > SHOWN && (
        <p className="soft">
          Showing {SHOWN} of {filtered.length.toLocaleString()}. Search to find the rest.
        </p>
      )}
    </section>
  );
}
