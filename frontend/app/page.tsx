"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  getMeta,
  getRecommendations,
  importSample,
  listLibraries,
  listTracks,
} from "@/lib/api";
import { fetchWithRetry, pickLibraryId } from "@/lib/libraries";
import type { Intent, Library, RecommendationItem, ServerMeta, Track } from "@/lib/types";
import { ImportPanel } from "@/components/ImportPanel";
import { LibraryManager } from "@/components/LibraryManager";
import { TrackPicker } from "@/components/TrackPicker";
import { RecommendationCard } from "@/components/RecommendationCard";
import { IntentSelector } from "@/components/IntentSelector";
import { ExportPanel } from "@/components/ExportPanel";
import { PerformanceBooth } from "@/components/PerformanceBooth";
import { SetPlanner } from "@/components/SetPlanner";

const MAX_DECKS = 4;
type Mode = "library" | "live" | "plan";

export default function Home() {
  const [libraries, setLibraries] = useState<Library[]>([]);
  const [meta, setMeta] = useState<ServerMeta | null>(null);
  const [tracks, setTracks] = useState<Track[]>([]);
  const [mode, setMode] = useState<Mode>("library");
  const [selected, setSelected] = useState<Track | null>(null);
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [intent, setIntent] = useState<Intent | "">("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Live-mode deck slots (null = empty). The booth is a read-only mirror: the
  // live-sync layer populates these from "what's playing" in your DJ software.
  const [slots, setSlots] = useState<(Track | null)[]>(() =>
    Array(MAX_DECKS).fill(null)
  );

  // Live sync mirrors "what's playing" wholesale into the deck slots.
  const syncDecks = useCallback(
    (next: (Track | null)[]) => setSlots(next),
    []
  );

  const refreshTracks = useCallback(async () => {
    try {
      setError(null);
      const [server, libs, all] = await Promise.all([
        fetchWithRetry(() => getMeta()),
        fetchWithRetry(() => listLibraries()),
        fetchWithRetry(() => listTracks()),
      ]);
      setMeta(server);
      setLibraries(libs);
      // Hide tracks whose audio file is missing (e.g. unplugged USB / deleted) —
      // they can't be played, so they shouldn't be pickable or suggested.
      setTracks(all.filter((t) => t.available));
    } catch (e) {
      setLibraries([]);
      setTracks([]);
      setError(e instanceof Error ? e.message : "Could not reach the backend.");
    }
  }, []);

  const liveLibraryId = useMemo(
    () => pickLibraryId(libraries, tracks, "serato"),
    [libraries, tracks]
  );

  // First visit online: start with the sample crate so there's something to try.
  const start = useCallback(async () => {
    try {
      const server = await fetchWithRetry(() => getMeta());
      if (server.hosted && (await listLibraries()).length === 0) await importSample();
    } catch {
      /* refreshTracks reports what went wrong */
    }
    await refreshTracks();
  }, [refreshTracks]);

  useEffect(() => {
    start();
  }, [start]);

  useEffect(() => {
    if (!selected) {
      setRecs([]);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    getRecommendations(selected.id, 5, intent || undefined)
      .then((res) => {
        if (!cancelled) setRecs(res.recommendations);
      })
      .catch((e) => {
        if (!cancelled) setError(e instanceof Error ? e.message : "Failed.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selected, intent]);

  return (
    <div className={`container mode-${mode}`}>
      <header className="header">
        <h1>Camelot · DJ Transition Engine</h1>
        <div className="tabs" role="tablist">
          <button
            role="tab"
            aria-selected={mode === "library"}
            className={`tab ${mode === "library" ? "active" : ""}`}
            onClick={() => setMode("library")}
          >
            Library
          </button>
          <button
            role="tab"
            aria-selected={mode === "live"}
            className={`tab ${mode === "live" ? "active" : ""}`}
            onClick={() => setMode("live")}
          >
            Live assistant
          </button>
          <button
            role="tab"
            aria-selected={mode === "plan"}
            className={`tab ${mode === "plan" ? "active" : ""}`}
            onClick={() => setMode("plan")}
          >
            Set planner
          </button>
        </div>
      </header>

      {mode === "live" ? (
        <PerformanceBooth
          slots={slots}
          tracks={tracks}
          libraryId={liveLibraryId}
          backendError={error}
          hosted={meta?.hosted ?? false}
          onLibraryChanged={refreshTracks}
          onSyncDecks={syncDecks}
        />
      ) : (
      <div className="grid">
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          <ImportPanel meta={meta} onImported={refreshTracks} />
          <LibraryManager libraries={libraries} onChanged={refreshTracks} />
          {mode === "library" && (
            <TrackPicker
              tracks={tracks}
              selectedId={selected?.id ?? null}
              onSelect={setSelected}
            />
          )}
        </div>

        {mode === "plan" ? (
          <SetPlanner tracks={tracks} libraryId={liveLibraryId} />
        ) : (
        <div>
          <div
            className="row"
            style={{ justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}
          >
            <h2 className="card-title" style={{ color: "var(--text-dim)", fontSize: 16, textTransform: "uppercase", letterSpacing: "0.08em", margin: 0 }}>
              3 · Recommended transitions
            </h2>
            {selected && <IntentSelector value={intent} onChange={setIntent} />}
          </div>

          {selected && (
            <div className="now-playing">
              <div className="label">Now playing</div>
              <div className="track-title" style={{ fontSize: 18, marginTop: 4 }}>
                {selected.title}
              </div>
              <div className="track-meta">
                <span>{selected.artist ?? "Unknown artist"}</span>
                {selected.bpm && (
                  <span className="pill">{Math.round(selected.bpm)} BPM</span>
                )}
                {selected.camelot && <span className="pill">{selected.camelot}</span>}
                {selected.genre && <span className="pill">{selected.genre}</span>}
                {selected.energy && (
                  <span className="pill">Energy {selected.energy}</span>
                )}
              </div>
              {selected.comment && (
                <div className="muted" style={{ marginTop: 6 }}>
                  “{selected.comment}”
                </div>
              )}
              {recs.length > 0 && (
                <ExportPanel
                  trackIds={[selected.id, ...recs.map((r) => r.track.id)]}
                  defaultName={`Camelot - ${selected.title}`}
                />
              )}
            </div>
          )}

          {error && <p className="error">{error}</p>}
          {loading && <p className="muted">Scoring transitions…</p>}

          {!selected && !error && (
            <div className="empty">Select a track.</div>
          )}

          {!loading &&
            recs.map((item) => (
              <RecommendationCard key={item.track.id} item={item} />
            ))}

          {selected && !loading && recs.length === 0 && !error && (
            <div className="empty">No other tracks to suggest.</div>
          )}
        </div>
        )}
      </div>
      )}
    </div>
  );
}
