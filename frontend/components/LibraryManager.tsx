"use client";

import { useCallback, useEffect, useState } from "react";
import { deleteLibrary, listLibraries } from "@/lib/api";
import type { Library } from "@/lib/types";

export function LibraryManager({ onChanged }: { onChanged: () => void }) {
  const [libraries, setLibraries] = useState<Library[]>([]);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      setLibraries(await listLibraries());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load libraries.");
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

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
      await refresh();
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed.");
    } finally {
      setBusyId(null);
    }
  }

  if (libraries.length === 0) return null;

  return (
    <div className="card">
      <h2>Libraries</h2>
      {error && <p className="error">{error}</p>}
      <ul className="lib-list">
        {libraries.map((lib) => (
          <li key={lib.id} className="lib-row">
            <div className="lib-info">
              <span className="lib-name" title={lib.name}>
                {lib.name}
              </span>
              <span className="muted">
                {lib.source} · {lib.track_count} tracks
              </span>
            </div>
            <button
              className="linkbtn lib-del"
              onClick={() => handleDelete(lib)}
              disabled={busyId === lib.id}
            >
              {busyId === lib.id ? "Deleting…" : "Delete"}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
