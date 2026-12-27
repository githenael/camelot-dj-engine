"use client";

import { useState } from "react";
import { deleteLibrary } from "@/lib/api";
import type { Library } from "@/lib/types";

const SOURCES: Record<string, string> = { rekordbox: "Rekordbox", serato: "Serato" };

export function LibraryManager({
  libraries,
  onChanged,
}: {
  libraries: Library[];
  onChanged: () => void;
}) {
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleDelete(lib: Library) {
    if (
      !window.confirm(
        `Delete "${lib.name}" (${lib.track_count} tracks)? This removes its tracks from Camelot. Your audio files are untouched.`
      )
    )
      return;
    setBusyId(lib.id);
    setError(null);
    try {
      await deleteLibrary(lib.id);
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed.");
    } finally {
      setBusyId(null);
    }
  }

  if (libraries.length === 0) return null;

  return (
    <section className="panel">
      <h2>Your libraries</h2>
      {error && <p className="error">{error}</p>}
      <ul className="libs">
        {libraries.map((lib) => (
          <li key={lib.id}>
            <div>
              <b title={lib.name}>{lib.name}</b>
              <span className="who">
                {lib.track_count.toLocaleString()} tracks from {SOURCES[lib.source] ?? lib.source}
              </span>
            </div>
            <button
              type="button"
              className="link"
              aria-label={`Delete ${lib.name}`}
              onClick={() => handleDelete(lib)}
              disabled={busyId === lib.id}
            >
              {busyId === lib.id ? "Deleting…" : "Delete"}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
