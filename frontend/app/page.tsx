"use client";

import { useCallback, useEffect, useState } from "react";
import { getRecommendations, listTracks } from "@/lib/api";
import type { Intent, RecommendationItem, Track } from "@/lib/types";
import { ImportPanel } from "@/components/ImportPanel";
import { TrackPicker } from "@/components/TrackPicker";
import { RecommendationCard } from "@/components/RecommendationCard";
import { IntentSelector } from "@/components/IntentSelector";
import { ExportPanel } from "@/components/ExportPanel";
import { PerformanceBooth } from "@/components/PerformanceBooth";
import { SetPlanner } from "@/components/SetPlanner";

const MAX_DECKS = 4;
type Mode = "library" | "live" | "plan";

export default function Home() {
  const [tracks, setTracks] = useState<Track[]>([]);
  const [mode, setMode] = useState<Mode>("library");
  const [selected, setSelected] = useState<Track | null>(null);
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [intent, setIntent] = useState<Intent | "">("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hiddenCount, setHiddenCount] = useState(0);

  // Live-mode mix state: fixed deck slots (null = empty). A future Rekordbox /
  // Serato sync layer can populate these slots from "what's playing live".
  const [slots, setSlots] = useState<(Track | null)[]>(() =>
    Array(MAX_DECKS).fill(null)
  );

  // Load a track into a specific deck (drag-to-deck / drop). De-dupes across
  // decks so a track only sits on one deck at a time.
  const loadDeck = useCallback((index: number, t: Track) => {
    setSlots((s) => {
      const next = s.map((x) => (x && x.id === t.id ? null : x));
      next[index] = t;
      return next;
    });
  }, []);

  // Load into the first free deck (browser ▸ / "Load" on a suggestion). If all
  // decks are full, replaces the primary (last) deck.
  const addDeck = useCallback((t: Track) => {
    setSlots((s) => {
      if (s.some((x) => x?.id === t.id)) return s;
      const free = s.findIndex((x) => x === null);
      const next = [...s];
      next[free === -1 ? MAX_DECKS - 1 : free] = t;
      return next;
    });
  }, []);

  const removeDeck = useCallback(
    (index: number) =>
      setSlots((s) => s.map((x, i) => (i === index ? null : x))),
    []
  );
  const clearDecks = useCallback(
    () => setSlots(Array(MAX_DECKS).fill(null)),
    []
  );

  // Live sync mirrors "what's playing" wholesale into the deck slots.
  const syncDecks = useCallback(
    (next: (Track | null)[]) => setSlots(next),
    []
  );

  const refreshTracks = useCallback(async () => {
    try {
      // Hide tracks whose audio file is missing (e.g. unplugged USB / deleted) —
      // they can't be played, so they shouldn't be pickable or suggested.
      const all = await listTracks();
      const playable = all.filter((t) => t.available);
      setHiddenCount(all.length - playable.length);
      setTracks(playable);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not reach the backend.");
    }
  }, []);

  useEffect(() => {
    refreshTracks();
  }, [refreshTracks]);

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
        <p>
          {mode === "library"
            ? "Pick the track that's playing — get the 5 best next songs, scored by harmonic mixing, tempo, energy, and genre."
            : mode === "live"
              ? "Build a live mix state across up to 4 decks — get next-track suggestions that update as the set progresses."
              : "Plan a full set journey — choose a vibe or BPM range, a length, and an energy curve."}
        </p>
        {hiddenCount > 0 && (
          <p className="muted" style={{ marginTop: -6, fontSize: 12 }}>
            {hiddenCount} track{hiddenCount === 1 ? "" : "s"} hidden — file not found
            (plug the drive back in to restore).
          </p>
        )}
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
          libraryId={tracks[0]?.library_id ?? null}
          onLoadDeck={loadDeck}
          onAdd={addDeck}
          onRemoveDeck={removeDeck}
          onClear={clearDecks}
          onSyncDecks={syncDecks}
        />
      ) : (
      <div className="grid">
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          <ImportPanel onImported={refreshTracks} />
          {mode === "library" && (
            <TrackPicker
              tracks={tracks}
              selectedId={selected?.id ?? null}
              onSelect={setSelected}
            />
          )}
        </div>

        {mode === "plan" ? (
          <SetPlanner tracks={tracks} />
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
            <div className="empty">Select a track to see recommendations.</div>
          )}

          {!loading &&
            recs.map((item) => (
              <RecommendationCard key={item.track.id} item={item} />
            ))}

          {selected && !loading && recs.length === 0 && !error && (
            <div className="empty">
              No other tracks in this library to recommend yet.
            </div>
          )}
        </div>
        )}
      </div>
      )}
    </div>
  );
}
