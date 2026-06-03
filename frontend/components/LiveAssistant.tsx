"use client";

import { useCallback, useEffect, useState } from "react";
import { getMixRecommendations } from "@/lib/api";
import type {
  Intent,
  MixAnchor,
  RecommendationItem,
  Track,
} from "@/lib/types";
import { IntentSelector } from "@/components/IntentSelector";
import { RecommendationCard } from "@/components/RecommendationCard";
import { ExportPanel } from "@/components/ExportPanel";

const MAX_DECKS = 4;

function deckMeta(t: Track): string[] {
  const parts: string[] = [];
  if (t.bpm) parts.push(`${Math.round(t.bpm)} BPM`);
  if (t.camelot) parts.push(t.camelot);
  if (t.energy) parts.push(`E${t.energy}`);
  return parts;
}

export function LiveAssistant({
  decks,
  onRemoveDeck,
  onCue,
  onClear,
}: {
  decks: Track[];
  onRemoveDeck: (id: number) => void;
  onCue: (track: Track) => void;
  onClear: () => void;
}) {
  const [intent, setIntent] = useState<Intent | "">("");
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [anchor, setAnchor] = useState<MixAnchor | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshedAt, setRefreshedAt] = useState<string | null>(null);

  // Re-fetch whenever the mix state (active decks) or intent changes — this is
  // the "live" refresh: every transition re-scores against the new MixState.
  const deckKey = decks.map((d) => d.id).join(",");

  const refresh = useCallback(
    (signal?: AbortSignal) => {
      if (decks.length === 0) {
        setRecs([]);
        setAnchor(null);
        return;
      }
      setLoading(true);
      setError(null);
      getMixRecommendations(
        {
          active_track_ids: decks.map((d) => d.id),
          intent: intent || undefined,
          limit: 5,
        },
        signal
      )
        .then((res) => {
          setRecs(res.recommendations);
          setAnchor(res.anchor);
          setRefreshedAt(new Date().toLocaleTimeString());
        })
        .catch((e: unknown) => {
          if (e instanceof DOMException && e.name === "AbortError") return;
          setError(e instanceof Error ? e.message : "Failed to score the mix.");
        })
        .finally(() => setLoading(false));
    },
    // deckKey captures the deck ids; decks itself is stable enough per render
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [deckKey, intent]
  );

  useEffect(() => {
    const ctrl = new AbortController();
    refresh(ctrl.signal);
    return () => ctrl.abort();
  }, [refresh]);

  const primary = decks[decks.length - 1] ?? null;

  return (
    <div>
      <div
        className="row"
        style={{ justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}
      >
        <h2 className="section-title">Live mix assistant</h2>
        <div className="row" style={{ gap: 8 }}>
          {decks.length > 0 && <IntentSelector value={intent} onChange={setIntent} />}
          <button
            className="btn btn-sm"
            onClick={() => refresh()}
            disabled={decks.length === 0 || loading}
          >
            {loading ? "Scoring…" : "Refresh"}
          </button>
        </div>
      </div>

      <div className="mixstate">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <div className="label">
            Mix state · {decks.length}/{MAX_DECKS} deck
            {decks.length === 1 ? "" : "s"} active
          </div>
          {decks.length > 0 && (
            <button className="linkbtn" onClick={onClear}>
              Clear
            </button>
          )}
        </div>

        {decks.length === 0 ? (
          <p className="muted" style={{ marginTop: 8 }}>
            Add a track from the left to start the mix. As you cue transitions,
            recommendations update against the live mix state.
          </p>
        ) : (
          <>
            <div className="decks">
              {decks.map((t, i) => (
                <div
                  key={t.id}
                  className={`deck ${t.id === primary?.id ? "primary" : ""}`}
                >
                  <div className="deck-head">
                    <span className="deck-no">
                      Deck {i + 1}
                      {t.id === primary?.id ? " · mixing from" : ""}
                    </span>
                    <button
                      className="deck-x"
                      onClick={() => onRemoveDeck(t.id)}
                      aria-label={`Remove ${t.title}`}
                    >
                      ×
                    </button>
                  </div>
                  <div className="track-title" style={{ fontSize: 13 }}>
                    {t.title}
                  </div>
                  <div className="track-meta">
                    {deckMeta(t).map((m) => (
                      <span key={m} className="pill">
                        {m}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            {anchor && (
              <div className="muted mix-target">
                Mixing toward{" "}
                {anchor.bpm ? `${Math.round(anchor.bpm)} BPM` : "—"}
                {anchor.camelot ? ` · ${anchor.camelot}` : ""}
                {anchor.energy ? ` · energy ${anchor.energy}` : ""}
                {anchor.genre ? ` · ${anchor.genre}` : ""}
              </div>
            )}

            {recs.length > 0 && (
              <ExportPanel
                trackIds={[...decks.map((d) => d.id), ...recs.map((r) => r.track.id)]}
                defaultName={`Camelot Live - ${primary?.title ?? "set"}`}
              />
            )}
          </>
        )}
      </div>

      {error && <p className="error">{error}</p>}

      {decks.length > 0 && (
        <div
          className="row"
          style={{ justifyContent: "space-between", margin: "4px 2px 10px" }}
        >
          <span className="muted">Next-track suggestions</span>
          {refreshedAt && !loading && (
            <span className="muted">updated {refreshedAt}</span>
          )}
        </div>
      )}

      {decks.length > 0 &&
        recs.map((item) => (
          <RecommendationCard
            key={item.track.id}
            item={item}
            cueLabel="Cue ▸"
            onCue={onCue}
            cueDisabled={decks.length >= MAX_DECKS}
          />
        ))}

      {decks.length > 0 && !loading && recs.length === 0 && !error && (
        <div className="empty">No other tracks in this library to suggest.</div>
      )}
    </div>
  );
}
