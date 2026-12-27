"use client";

import { useEffect, useState } from "react";
import type { Track } from "@/lib/types";
import { keyColor } from "@/lib/camelot";
import { Platter } from "@/components/Platter";

const WARN_SECONDS = 30; // highlight when this little time remains

function fmtTime(s: number | null): string {
  if (s == null) return "--:--";
  const clamped = Math.max(0, s);
  const m = Math.floor(clamped / 60);
  const sec = Math.floor(clamped % 60);
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

/** One deck in the DJ's software. Read-only: it shows what's loaded there. */
export function Deck({
  index,
  track,
  startedAt = null,
  playing = true,
}: {
  index: number;
  track: Track | null;
  startedAt?: number | null;
  playing?: boolean;
}) {
  const [nowSec, setNowSec] = useState(() => Date.now() / 1000);

  // Tick once a second while a live start time is known, to drive the countdown.
  useEffect(() => {
    if (startedAt == null) return;
    setNowSec(Date.now() / 1000);
    const id = setInterval(() => setNowSec(Date.now() / 1000), 1000);
    return () => clearInterval(id);
  }, [startedAt]);

  if (!track) {
    return (
      <div className="deck empty">
        <h3>Deck {index + 1}</h3>
        <p className="soft">Waiting for a track</p>
      </div>
    );
  }

  const length = track.duration_seconds;
  const remaining = startedAt != null && length ? length - (nowSec - startedAt) : null;
  const ending = remaining != null && remaining <= WARN_SECONDS;
  const played =
    remaining != null && length ? Math.min(1, Math.max(0, 1 - remaining / length)) : null;

  return (
    <div
      className={`deck ${playing ? "playing" : ""} ${ending ? "ending" : ""}`}
      style={{ "--c": keyColor(track.camelot).color } as React.CSSProperties}
    >
      <div className="deck-top">
        <h3>Deck {index + 1}</h3>
        <span className={ending && playing ? "flag" : "soft"}>
          {ending && playing ? "Switch soon" : playing ? "On air" : "Cued"}
        </span>
      </div>
      <div className="deck-body">
        <Platter track={track} playing={playing} />
        <div className="deck-info">
          <b title={track.title}>{track.title}</b>
          <p className="who">{track.artist ?? "Unknown artist"}</p>
          <p className="deck-readout">
            <span className="deck-bpm">{track.bpm ? track.bpm.toFixed(1) : "?"}</span> BPM
            <span
              className="deck-time"
              title={remaining != null ? "Time left (estimate)" : undefined}
            >
              {remaining != null ? `${fmtTime(remaining)} left` : fmtTime(length)}
            </span>
          </p>
        </div>
      </div>
      {played != null && (
        <div className="played" aria-hidden="true">
          <span style={{ width: `${played * 100}%` }} />
        </div>
      )}
    </div>
  );
}
