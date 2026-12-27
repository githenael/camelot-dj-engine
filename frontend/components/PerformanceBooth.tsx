"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  getLiveState,
  getMixRecommendations,
  importLibrary,
  sendSeratoSession,
  startLiveSession,
  stopLiveSession,
} from "@/lib/api";
import {
  canReadFolders,
  pickSeratoFolder,
  readDatabase,
  watchSessions,
  type SeratoFolder,
} from "@/lib/seratoFolder";
import type {
  Intent,
  LiveDeck,
  LiveSourceKind,
  LiveStateResponse,
  MixAnchor,
  RecommendationItem,
  Track,
} from "@/lib/types";
import { facts } from "@/lib/facts";
import { keyColor } from "@/lib/camelot";
import { KeyBullet } from "@/components/KeyBullet";
import { Deck } from "@/components/Deck";
import { BrowserTable } from "@/components/BrowserTable";
import { RecommendationCard } from "@/components/RecommendationCard";
import { IntentSelector } from "@/components/IntentSelector";
import { RekordboxHelp } from "@/components/RekordboxHelp";

const SLOTS = 4;
const LIVE_POLL_MS = 2500;
// The Rekordbox helper reports at least every 10 seconds.
const HELPER_SILENT_SECONDS = 30;

const SOURCE_NAMES: Record<LiveSourceKind, string> = {
  simulator: "the demo",
  file: "the now-playing file",
  serato: "Serato",
  serato_browser: "Serato",
  rekordbox: "Rekordbox",
};

// The booth is a read-only mirror of your DJ software: decks are populated by
// the live-sync layer (Serato, Rekordbox or the simulator), not by hand. Queueing
// happens in your DJ software; Camelot just reflects it and suggests what mixes next.
export function PerformanceBooth({
  slots,
  tracks,
  libraryId,
  backendError,
  hosted,
  onLibraryChanged,
  onSyncDecks,
}: {
  slots: (Track | null)[];
  tracks: Track[];
  libraryId: number | null;
  backendError?: string | null;
  hosted: boolean;
  onLibraryChanged: () => void;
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
  const [chosenSource, setSourceKind] = useState<LiveSourceKind | null>(null);
  const sourceKind = chosenSource ?? (hosted ? "simulator" : "serato");
  const [connecting, setConnecting] = useState(false);
  const [seratoFolder, setSeratoFolder] = useState<SeratoFolder | null>(null);
  const [helperSilentFor, setHelperSilentFor] = useState<number | null>(null);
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
  const libraryChangedRef = useRef(onLibraryChanged);
  libraryChangedRef.current = onLibraryChanged;

  // Rekordbox and Serato online bring their own library with them.
  const needsLibrary = sourceKind !== "rekordbox" && sourceKind !== "serato_browser";
  const blocked = needsLibrary && libraryId == null;
  const helperConnected =
    helperSilentFor != null && helperSilentFor < HELPER_SILENT_SECONDS;

  const active = useMemo(() => slots.filter(Boolean) as Track[], [slots]);
  const activeIds = useMemo(() => new Set(active.map((t) => t.id)), [active]);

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
        {
          active_track_ids: active.map((t) => t.id),
          intent: intent || undefined,
          limit: 5,
        },
        signal,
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
    [deckKey, intent],
  );

  useEffect(() => {
    const ctrl = new AbortController();
    refresh(ctrl.signal);
    return () => ctrl.abort();
  }, [refresh]);

  // Live sync: start a backend session and poll deck state, mirroring it into
  // the booth's slots. For Serato online, this page is also what reads the
  // history file; for Rekordbox, a helper on the DJ's computer reports it.
  const liveLibraryId = needsLibrary ? libraryId : null;
  useEffect(() => {
    if (!syncOn) return;
    if (needsLibrary && liveLibraryId == null) {
      setLiveError("Import a library before going live.");
      setSyncOn(false);
      return;
    }
    let timer: ReturnType<typeof setInterval> | null = null;
    let stopWatching: (() => void) | null = null;
    let helperSeen = false;
    let cancelled = false;
    const ctrl = new AbortController();

    function show(state: LiveStateResponse) {
      if (cancelled || !state.active) return;
      setLiveError(null);
      setHelperSilentFor(state.seconds_since_push);
      if (sourceKind === "rekordbox" && state.seconds_since_push != null && !helperSeen) {
        helperSeen = true; // it sends the library before its first report
        libraryChangedRef.current();
      }
      applyState(state.decks, SOURCE_NAMES[sourceKind]);
    }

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
          library_id: liveLibraryId ?? undefined,
          interval_seconds: 20,
        });
        if (cancelled) return;
        show(started);
        if (sourceKind === "serato_browser" && seratoFolder?.sessions) {
          stopWatching = watchSessions(
            seratoFolder.sessions,
            async (bytes) => show(await sendSeratoSession(bytes)),
            (e) => {
              if (!cancelled)
                setLiveError(
                  e instanceof Error ? e.message : "Couldn't read Serato's history.",
                );
            },
          );
        }
        timer = setInterval(async () => {
          try {
            show(await getLiveState(ctrl.signal));
          } catch (e) {
            if (cancelled) return;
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
      stopWatching?.();
      setLiveMeta([]);
      setHelperSilentFor(null);
      stopLiveSession().catch(() => {});
    };
  }, [syncOn, sourceKind, needsLibrary, liveLibraryId, seratoFolder]);

  async function toggleLive() {
    if (syncOn) return setSyncOn(false);
    if (sourceKind !== "serato_browser" || seratoFolder) return setSyncOn(true);
    // First time with Serato online: get the folder, then its library.
    setConnecting(true);
    setLiveError(null);
    try {
      const folder = await pickSeratoFolder();
      if (!folder) return;
      if (!folder.sessions) {
        throw new Error(
          "That folder has no play history. Pick the _Serato_ folder in your Music folder.",
        );
      }
      await importLibrary(await readDatabase(folder), "serato", folder.libraryName);
      onLibraryChanged();
      setSeratoFolder(folder);
      setSyncOn(true);
    } catch (e) {
      setLiveError(e instanceof Error ? e.message : "Couldn't open that folder.");
    } finally {
      setConnecting(false);
    }
  }

  return (
    <div className="booth">
      <section className="panel live-bar">
        <button
          type="button"
          className={`go ${syncOn ? "on" : ""}`}
          onClick={toggleLive}
          disabled={
            blocked ||
            connecting ||
            (sourceKind === "serato_browser" && !canReadFolders())
          }
        >
          {syncOn ? "Stop" : connecting ? "Connecting…" : "Go live"}
        </button>
        <div className="inline">
          <label htmlFor="live-source">with</label>
          <select
            id="live-source"
            className="input"
            value={sourceKind}
            disabled={syncOn || connecting}
            onChange={(e) => setSourceKind(e.target.value as LiveSourceKind)}
          >
            {hosted ? (
              <>
                <option value="simulator">a demo</option>
                <option value="serato_browser">Serato</option>
              </>
            ) : (
              <>
                <option value="serato">Serato</option>
                <option value="simulator">a demo</option>
              </>
            )}
            <option value="rekordbox">Rekordbox</option>
          </select>
        </div>
        {blocked && (
          <span className="error">
            {backendError ?? "Import a library before going live."}
          </span>
        )}
        {syncOn && liveInfo && (sourceKind !== "rekordbox" || helperConnected) && (
          <span className="soft">
            Following {liveInfo.source}, last checked {liveInfo.updatedAt}
            {liveInfo.unmatched > 0 && `. ${liveInfo.unmatched} not in your library`}
          </span>
        )}
        {syncOn && sourceKind === "rekordbox" && !helperConnected && (
          <span className="soft" role="status">
            {helperSilentFor == null
              ? "Waiting for the helper to connect"
              : "The helper stopped reporting. Is it still running?"}
          </span>
        )}
        {liveError && (
          <span className="error" role="alert">
            {liveError}
          </span>
        )}
      </section>

      {sourceKind === "serato_browser" && !seratoFolder && (
        <p className="note">
          {canReadFolders()
            ? "Press Go live and choose the _Serato_ folder inside your Music folder. Camelot reads your library and follows what you play. It can't change your files, and your music is never uploaded. Keep this tab open while you play."
            : "Serato sync needs Chrome or Edge on the computer you DJ with."}
        </p>
      )}
      {sourceKind === "rekordbox" && syncOn && !helperConnected && <RekordboxHelp />}

      <div className="decks">
        {Array.from({ length: SLOTS }).map((_, i) => (
          <Deck
            key={i}
            index={i}
            track={slots[i] ?? null}
            startedAt={liveMeta[i]?.startedAt ?? null}
            playing={liveMeta[i]?.playing}
          />
        ))}
      </div>

      <div className="columns even">
        <section className="panel">
          <div className="panel-head">
            <h2>Play next</h2>
            {active.length > 0 && <IntentSelector value={intent} onChange={setIntent} />}
          </div>
          {error && <p className="error">{error}</p>}
          {active.length === 0 && (
            <p className="soft">Suggestions show up here once something is playing.</p>
          )}
          {active.length > 0 && anchor && (
            <ol
              className="route"
              style={{ "--line": keyColor(anchor.camelot).color } as React.CSSProperties}
            >
              <li className="stop start">
                <KeyBullet camelot={anchor.camelot} />
                <h3>{active.length > 1 ? "Your decks together" : active[0].title}</h3>
                <p className="who">{facts(anchor)}</p>
              </li>
              {recs.map((item) => (
                <RecommendationCard key={item.track.id} item={item} />
              ))}
            </ol>
          )}
          {active.length > 0 && !loading && recs.length === 0 && !error && (
            <p className="soft">No other tracks to suggest.</p>
          )}
          {active.length > 0 && (
            <p className="inline export">
              <button
                type="button"
                className="plain"
                onClick={() => refresh()}
                disabled={loading}
              >
                {loading ? "Finding…" : "Refresh"}
              </button>
              {refreshedAt && <span className="soft">Updated {refreshedAt}</span>}
            </p>
          )}
        </section>

        <BrowserTable tracks={tracks} activeIds={activeIds} />
      </div>
    </div>
  );
}
