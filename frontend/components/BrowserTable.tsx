"use client";

import { useMemo, useState } from "react";
import type { Track } from "@/lib/types";
import { camelotColor } from "@/lib/camelot";
import { Waveform } from "@/components/Waveform";
import { DRAG_TYPE } from "@/components/Deck";

function fmtTime(s: number | null): string {
  if (s == null) return "—";
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

// Rekordbox/Serato-style collection browser. Rows are draggable onto decks and
// double-click (or the ▸ button) loads into the next free deck.
export function BrowserTable({
  tracks,
  activeIds,
  onLoad,
  readOnly = false,
}: {
  tracks: Track[];
  activeIds: Set<number>;
  onLoad: (t: Track) => void;
  readOnly?: boolean;
}) {
  const [q, setQ] = useState("");

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    if (!needle) return tracks;
    return tracks.filter(
      (t) =>
        t.title.toLowerCase().includes(needle) ||
        (t.artist ?? "").toLowerCase().includes(needle)
    );
  }, [tracks, q]);

  return (
    <div className="card browser">
      <div className="browser-head">
        <h2 style={{ margin: 0 }}>Collection · {tracks.length} tracks</h2>
        <input
          className="input browser-search"
          placeholder="Search collection…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>

      <div className="browser-scroll">
        <table className="track-table">
          <thead>
            <tr>
              <th className="c-num">#</th>
              <th className="c-key">Key</th>
              <th className="c-bpm">BPM</th>
              <th className="c-wave">Preview</th>
              <th>Title</th>
              <th>Artist</th>
              <th className="c-energy">Energy</th>
              <th className="c-time">Time</th>
              {!readOnly && <th className="c-load" />}
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, 200).map((t, i) => (
              <tr
                key={t.id}
                className={activeIds.has(t.id) ? "loaded" : ""}
                draggable={!readOnly}
                onDragStart={
                  readOnly
                    ? undefined
                    : (e) => e.dataTransfer.setData(DRAG_TYPE, String(t.id))
                }
                onDoubleClick={readOnly ? undefined : () => onLoad(t)}
              >
                <td className="c-num">{i + 1}</td>
                <td className="c-key">
                  <span
                    className="key-dot"
                    style={{ background: camelotColor(t.camelot) }}
                  />
                  {t.camelot ?? "—"}
                </td>
                <td className="c-bpm">{t.bpm ? Math.round(t.bpm) : "—"}</td>
                <td className="c-wave">
                  <Waveform seed={t.id} bars={28} className="wave-mini" />
                </td>
                <td className="cell-title">{t.title}</td>
                <td className="cell-dim">{t.artist ?? "—"}</td>
                <td className="c-energy">{t.energy ? `E${t.energy}` : "—"}</td>
                <td className="c-time cell-dim">{fmtTime(t.duration_seconds)}</td>
                {!readOnly && (
                  <td className="c-load">
                    <button
                      className="load-btn"
                      onClick={() => onLoad(t)}
                      aria-label={`Load ${t.title} to a deck`}
                      title="Load to next free deck"
                    >
                      ▸
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && (
          <p className="muted" style={{ padding: 16 }}>
            No tracks match “{q}”.
          </p>
        )}
      </div>
    </div>
  );
}
