"use client";

import { useMemo, useState } from "react";
import type { Track } from "@/lib/types";
import { KeyBullet } from "@/components/KeyBullet";

function fmtTime(s: number | null): string {
  if (s == null) return "";
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

/** The whole collection, with what's on the decks marked. */
export function BrowserTable({
  tracks,
  activeIds,
}: {
  tracks: Track[];
  activeIds: Set<number>;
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
    <section className="panel">
      <h2>Your collection</h2>
      <input
        className="input"
        placeholder={`Search ${tracks.length.toLocaleString()} tracks`}
        aria-label="Search your collection"
        value={q}
        onChange={(e) => setQ(e.target.value)}
      />

      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Key</th>
              <th>Track</th>
              <th className="num">BPM</th>
              <th className="num">Energy</th>
              <th className="num">Time</th>
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, 200).map((t) => (
              <tr key={t.id} className={activeIds.has(t.id) ? "loaded" : ""}>
                <td>
                  <KeyBullet camelot={t.camelot} />
                </td>
                <td>
                  <b>{t.title}</b>
                  <span className="who">{t.artist ?? ""}</span>
                </td>
                <td className="num">{t.bpm ? Math.round(t.bpm) : ""}</td>
                <td className="num">{t.energy ?? ""}</td>
                <td className="num">{fmtTime(t.duration_seconds)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && q && <p className="soft">No tracks match “{q}”.</p>}
      </div>
    </section>
  );
}
