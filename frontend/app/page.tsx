"use client";

import { useCallback, useEffect, useState } from "react";
import { getRecommendations, listTracks } from "@/lib/api";
import type { Intent, RecommendationItem, Track } from "@/lib/types";
import { ImportPanel } from "@/components/ImportPanel";
import { TrackPicker } from "@/components/TrackPicker";
import { RecommendationCard } from "@/components/RecommendationCard";
import { IntentSelector } from "@/components/IntentSelector";
import { ExportPanel } from "@/components/ExportPanel";

export default function Home() {
  const [tracks, setTracks] = useState<Track[]>([]);
  const [selected, setSelected] = useState<Track | null>(null);
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [intent, setIntent] = useState<Intent | "">("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshTracks = useCallback(async () => {
    try {
      setTracks(await listTracks());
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
    <div className="container">
      <header className="header">
        <h1>DJ Transition Intelligence Engine</h1>
        <p>
          Pick the track that&apos;s playing — get the 5 best next songs, scored by
          harmonic mixing, tempo, energy, and genre.
        </p>
      </header>

      <div className="grid">
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          <ImportPanel onImported={refreshTracks} />
          <TrackPicker
            tracks={tracks}
            selectedId={selected?.id ?? null}
            onSelect={setSelected}
          />
        </div>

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
      </div>
    </div>
  );
}
