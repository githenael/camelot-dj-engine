"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  getLiveState,
  getMixRecommendations,
  startLiveSession,
  stopLiveSession,
} from "@/lib/api";
import type {
  Intent,
  LiveDeck,
  LiveSourceKind,
  MixAnchor,
  RecommendationItem,
  Track,
} from "@/lib/types";
import { Deck } from "@/components/Deck";
import { BrowserTable } from "@/components/BrowserTable";
import { RecommendationCard } from "@/components/RecommendationCard";
import { IntentSelector } from "@/components/IntentSelector";
import { ExportPanel } from "@/components/ExportPanel";

const SLOTS = 4;
const LIVE_POLL_MS = 2500;

export function PerformanceBooth({
  slots,
  tracks,
  libraryId,
  onLoadDeck,
  onAdd,
  onRemoveDeck,
  onClear,
  onSyncDecks,
}: {
  slots: (Track | null)[];
  tracks: Track[];
  libraryId: number | null;
  onLoadDeck: (index: number, track: Track) => void;
  onAdd: (track: Track) => void;
  onRemoveDeck: (index: number) => void;
  onClear: () => void;
  onSyncDecks: (next: (Track | null)[]) => void;
}) {
  const [intent, setIntent] = useState<Intent | "">("");
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [anchor, setAnchor] = useState<MixAnchor | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshedAt, setRefreshedAt] = useState<string | null>(null);

  // ----- live sync -----
  const [syncOn, setSyncOn] = useState(false);
  const [sourceKind, setSourceKind] = useState<LiveSourceKind>("simulator");
  const [liveError, setLiveError] = useState<string | null>(null);
  const [liveInfo, setLiveInfo] = useState<{
    source: string;
    updatedAt: string;
    unmatched: number;
  } | null>(null);
  // Per-slot live metadata (start time + playing) so decks can count down.
  const [liveMeta, setLiveMeta] = useState<
    ({ startedAt: number | null; playing: boolean } | null)[]
  >([]);
  const syncRef = useRef(onSyncDecks);
  syncRef.current = onSyncDecks;

  const active = useMemo(() => slots.filter(Boolean) as Track[], [slots]);
  const activeIds = useMemo(() => new Set(active.map((t) => t.id)), [active]);
  const primaryIndex = useMemo(() => {
    let idx = -1;
    slots.forEach((t, i) => {
      if (t) idx = i;
    });
    return idx;
  }, [slots]);
  const primary = primaryIndex >= 0 ? slots[primaryIndex] : null;

  const deckKey = active.map((t) => t.id).join(",");

  const refresh = useCallback(
    (signal?: AbortSignal) => {
      if (active.length === 0) {
        setRecs([]);
        setAnchor(null);
        return;
      }
      setLoading(true);
      setError(null);
      getMixRecommendations(
        { active_track_ids: active.map((t) => t.id), intent: intent || undefined, limit: 5 },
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
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [deckKey, intent]
  );

  useEffect(() => {
    const ctrl = new AbortController();
    refresh(ctrl.signal);
    return () => ctrl.abort();
  }, [refresh]);

  const dropOnDeck = useCallback(
    (index: number, id: number) => {
      const t = tracks.find((x) => x.id === id);
      if (t) onLoadDeck(index, t);
    },
    [tracks, onLoadDeck]
  );

  // Live sync: start a backend session and poll deck state, mirroring it into
  // the booth's slots. A future Rekordbox/Serato bridge feeds the same endpoint.
  useEffect(() => {
    if (!syncOn) return;
    if (libraryId == null) {
      setLiveError("Import a library before going live.");
      setSyncOn(false);
      return;
    }
    let timer: ReturnType<typeof setInterval> | null = null;
    let cancelled = false;
    const ctrl = new AbortController();

    function applyState(decks: LiveDeck[], source: string) {
      const next: (Track | null)[] = Array(SLOTS).fill(null);
      const meta: ({ startedAt: number | null; playing: boolean } | null)[] =
        Array(SLOTS).fill(null);
      let unmatched = 0;
      for (const d of decks) {
        if (d.track) {
          const idx = Math.min(SLOTS - 1, Math.max(0, d.deck - 1));
          next[idx] = d.track;
          meta[idx] = { startedAt: d.started_at, playing: d.playing };
        } else if (d.reported.title) {
          unmatched += 1;
        }
      }
      syncRef.current(next);
      setLiveMeta(meta);
      setLiveInfo({
        source,
        updatedAt: new Date().toLocaleTimeString(),
        unmatched,
      });
    }

    (async () => {
      try {
        setLiveError(null);
        const started = await startLiveSession({
          source: sourceKind,
          library_id: libraryId,
          interval_seconds: 20,
        });
        if (cancelled) return;
        applyState(started.decks, started.source ?? sourceKind);
        timer = setInterval(async () => {
          try {
            const state = await getLiveState(ctrl.signal);
            if (!cancelled && state.active) {
              applyState(state.decks, state.source ?? sourceKind);
            }
          } catch (e) {
            if (e instanceof DOMException && e.name === "AbortError") return;
            setLiveError(e instanceof Error ? e.message : "Live poll failed.");
          }
        }, LIVE_POLL_MS);
      } catch (e) {
        if (!cancelled) {
          setLiveError(e instanceof Error ? e.message : "Could not go live.");
          setSyncOn(false);
        }
      }
    })();

    return () => {
      cancelled = true;
      ctrl.abort();
      if (timer) clearInterval(timer);
      setLiveMeta([]);
      stopLiveSession().catch(() => {});
    };
  }, [syncOn, sourceKind, libraryId]);

  return (
    <div className="booth">
      <div className="live-bar">
        <button
          className={`live-toggle ${syncOn ? "on" : ""}`}
          onClick={() => setSyncOn((v) => !v)}
          disabled={libraryId == null}
        >
          <span className="live-dot" />
          {syncOn ? "LIVE" : "Go live"}
        </button>
        <select
          className="select live-source"
          value={sourceKind}
          disabled={syncOn}
          onChange={(e) => setSourceKind(e.target.value as LiveSourceKind)}
        >
          <option value="simulator">Simulator (auto-DJ)</option>
          <option value="serato">Serato (live history)</option>
          <option value="file">Now-playing file (bridge)</option>
        </select>
        {syncOn && liveInfo && (
          <span className="muted">
            ◉ synced from {liveInfo.source} · {liveInfo.updatedAt}
            {liveInfo.unmatched > 0
              ? ` · ${liveInfo.unmatched} not in library`
              : ""}
          </span>
        )}
        {!syncOn && (
          <span className="muted">
            Mirror what&apos;s playing in your DJ software into the decks.
          </span>
        )}
        {liveError && <span className="error">{liveError}</span>}
      </div>

      <div className="booth-bar">
        <div>
          <div className="label">
            Mix state · {active.length}/{SLOTS} deck{active.length === 1 ? "" : "s"}
          </div>
          {anchor && active.length > 0 ? (
            <div className="mix-target" style={{ marginTop: 2 }}>
              Mixing toward{" "}
              <strong>{anchor.bpm ? `${Math.round(anchor.bpm)} BPM` : "—"}</strong>
              {anchor.camelot ? ` · ${anchor.camelot}` : ""}
              {anchor.energy ? ` · energy ${anchor.energy}` : ""}
              {anchor.genre ? ` · ${anchor.genre}` : ""}
            </div>
          ) : (
            <div className="muted" style={{ marginTop: 2 }}>
              Drag records onto the decks to build a live mix.
            </div>
          )}
        </div>
        <div className="row" style={{ gap: 8 }}>
          {active.length > 0 && <IntentSelector value={intent} onChange={setIntent} />}
          <button
            className="btn btn-sm"
            onClick={() => refresh()}
            disabled={active.length === 0 || loading}
          >
            {loading ? "Scoring…" : "Refresh"}
          </button>
          {active.length > 0 && !syncOn && (
            <button className="linkbtn" onClick={onClear}>
              Clear all
            </button>
          )}
        </div>
      </div>

      <div className="deck-rack">
        {Array.from({ length: SLOTS }).map((_, i) => (
          <Deck
            key={i}
            index={i}
            track={slots[i] ?? null}
            primary={i === primaryIndex}
            synced={syncOn}
            liveStartedAt={liveMeta[i]?.startedAt ?? null}
            livePlaying={liveMeta[i]?.playing}
            onRemove={() => onRemoveDeck(i)}
            onDropId={(id) => dropOnDeck(i, id)}
          />
        ))}
      </div>

      {active.length > 0 && recs.length > 0 && (
        <ExportPanel
          trackIds={[...active.map((t) => t.id), ...recs.map((r) => r.track.id)]}
          defaultName={`Camelot Live - ${primary?.title ?? "set"}`}
        />
      )}

      {error && <p className="error">{error}</p>}

      <div className="booth-lower">
        <div className="booth-suggestions">
          <div
            className="row"
            style={{ justifyContent: "space-between", margin: "0 2px 10px" }}
          >
            <h2 className="section-title">Next-track suggestions</h2>
            {refreshedAt && !loading && active.length > 0 && (
              <span className="muted">updated {refreshedAt}</span>
            )}
          </div>

          {active.length === 0 && (
            <div className="empty">Load a deck to get live suggestions.</div>
          )}
          {active.length > 0 &&
            recs.map((item) => (
              <RecommendationCard
                key={item.track.id}
                item={item}
                cueLabel="Load ▸"
                onCue={syncOn ? undefined : onAdd}
                cueDisabled={active.length >= SLOTS}
              />
            ))}
          {active.length > 0 && !loading && recs.length === 0 && !error && (
            <div className="empty">No other tracks to suggest.</div>
          )}
        </div>

        <BrowserTable
          tracks={tracks}
          activeIds={activeIds}
          onLoad={onAdd}
          readOnly={syncOn}
        />
      </div>
    </div>
  );
}
