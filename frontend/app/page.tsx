"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  getMeta,
  getRecommendations,
  importSample,
  listLibraries,
  listTracks,
} from "@/lib/api";
import { fetchWithRetry, pickLibraryId } from "@/lib/libraries";
import { facts } from "@/lib/facts";
import { keyColor } from "@/lib/camelot";
import type { Intent, Library, RecommendationItem, ServerMeta, Track } from "@/lib/types";
import { ImportPanel } from "@/components/ImportPanel";
import { LibraryManager } from "@/components/LibraryManager";
import { TrackPicker } from "@/components/TrackPicker";
import { KeyBullet } from "@/components/KeyBullet";
import { RecommendationCard } from "@/components/RecommendationCard";
import { IntentSelector } from "@/components/IntentSelector";
import { ExportPanel } from "@/components/ExportPanel";
import { PerformanceBooth } from "@/components/PerformanceBooth";
import { SetPlanner } from "@/components/SetPlanner";

const MAX_DECKS = 4;
type Mode = "library" | "live" | "plan";

const MODES: { value: Mode; tab: string; lede: string }[] = [
  {
    value: "library",
    tab: "Library",
    lede: "Pick the track that’s playing. Camelot finds what mixes best after it.",
  },
  {
    value: "live",
    tab: "Live",
    lede: "Follow along while you play in Serato or Rekordbox, with suggestions for whatever is on your decks.",
  },
  {
    value: "plan",
    tab: "Set planner",
    lede: "Say how long the set is and where the energy should go, and get a full tracklist.",
  },
];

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
  const answerRef = useRef<HTMLElement>(null);

  // On a phone the answer is below the list, so bring it into view.
  const pick = useCallback((track: Track) => {
    setSelected(track);
    const answer = answerRef.current;
    if (answer && answer.getBoundingClientRect().top > window.innerHeight * 0.6) {
      answer.scrollIntoView({ block: "start" });
    }
  }, []);

  // Live-mode deck slots (null = empty). The booth is a read-only mirror: the
  // live-sync layer populates these from "what's playing" in your DJ software.
  const [slots, setSlots] = useState<(Track | null)[]>(() => Array(MAX_DECKS).fill(null));

  // Live sync mirrors "what's playing" wholesale into the deck slots.
  const syncDecks = useCallback((next: (Track | null)[]) => setSlots(next), []);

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
    [libraries, tracks],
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

  const importing = (
    <div className="side libraries">
      <ImportPanel meta={meta} onImported={refreshTracks} />
      <LibraryManager libraries={libraries} onChanged={refreshTracks} />
    </div>
  );

  return (
    <>
      <header className="sign">
        <div className="sign-in">
          <h1 className="brand">
            <span className="brand-mark" aria-hidden="true">
              C
            </span>
            Camelot
          </h1>
          <div className="tabs" role="tablist">
            {MODES.map((m) => (
              <button
                key={m.value}
                type="button"
                role="tab"
                aria-selected={mode === m.value}
                className="tab"
                onClick={() => setMode(m.value)}
              >
                {m.tab}
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="page">
        <p className="lede">{MODES.find((m) => m.value === mode)?.lede}</p>

        {mode === "live" && (
          <PerformanceBooth
            slots={slots}
            tracks={tracks}
            libraryId={liveLibraryId}
            backendError={error}
            hosted={meta?.hosted ?? false}
            onLibraryChanged={refreshTracks}
            onSyncDecks={syncDecks}
          />
        )}

        {mode === "plan" && (
          <SetPlanner libraryId={liveLibraryId}>{importing}</SetPlanner>
        )}

        {mode === "library" && (
          <div className="columns">
            <div className="side">
              {tracks.length === 0 && importing}
              <TrackPicker
                tracks={tracks}
                selectedId={selected?.id ?? null}
                onSelect={pick}
              />
              {tracks.length > 0 && importing}
            </div>

            <section className="panel" ref={answerRef}>
              <div className="panel-head">
                <h2>Play next</h2>
                {selected && <IntentSelector value={intent} onChange={setIntent} />}
              </div>
              {error && <p className="error">{error}</p>}
              {!selected && !error && (
                <p className="soft">Pick a track to see what mixes well after it.</p>
              )}

              {selected && (
                <ol
                  className="route"
                  style={
                    { "--line": keyColor(selected.camelot).color } as React.CSSProperties
                  }
                >
                  <li className="stop start">
                    <KeyBullet
                      camelot={selected.camelot}
                      title={selected.musical_key ?? undefined}
                    />
                    <h3>{selected.title}</h3>
                    <p className="who">{selected.artist ?? "Unknown artist"}</p>
                    <p className="who">{facts(selected)}</p>
                    {selected.comment && <p className="who">“{selected.comment}”</p>}
                  </li>
                  {!loading &&
                    recs.map((item) => (
                      <RecommendationCard key={item.track.id} item={item} />
                    ))}
                </ol>
              )}
              {loading && <p className="soft">Finding what mixes…</p>}
              {selected && !loading && recs.length === 0 && !error && (
                <p className="soft">No other tracks to suggest.</p>
              )}
              {selected && !loading && recs.length > 0 && (
                <ExportPanel
                  trackIds={[selected.id, ...recs.map((r) => r.track.id)]}
                  defaultName={`Camelot - ${selected.title}`}
                />
              )}
            </section>
          </div>
        )}
      </main>
    </>
  );
}
