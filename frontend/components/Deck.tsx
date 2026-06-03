"use client";

import { useEffect, useState } from "react";
import type { Track } from "@/lib/types";
import { camelotColor } from "@/lib/camelot";
import { Platter } from "@/components/Platter";
import { Waveform } from "@/components/Waveform";

export const DRAG_TYPE = "text/plain";

const WARN_SECONDS = 30; // highlight when this little time remains

function fmtTime(s: number | null): string {
  if (s == null) return "--:--";
  const clamped = Math.max(0, s);
  const m = Math.floor(clamped / 60);
  const sec = Math.floor(clamped % 60);
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

export function Deck({
  index,
  track,
  primary = false,
  synced = false,
  liveStartedAt = null,
  livePlaying,
  onRemove,
  onDropId,
}: {
  index: number;
  track: Track | null;
  primary?: boolean;
  synced?: boolean;
  liveStartedAt?: number | null;
  livePlaying?: boolean;
  onRemove?: () => void;
  onDropId?: (id: number) => void;
}) {
  const [over, setOver] = useState(false);
  const [localPlaying, setLocalPlaying] = useState(true);
  const [nowSec, setNowSec] = useState(() => Date.now() / 1000);
  const color = track ? camelotColor(track.camelot) : undefined;
  const playing = synced ? livePlaying ?? true : localPlaying;

  // Tick once a second while a live start time is known, to drive the countdown.
  useEffect(() => {
    if (liveStartedAt == null) return;
    setNowSec(Date.now() / 1000);
    const id = setInterval(() => setNowSec(Date.now() / 1000), 1000);
    return () => clearInterval(id);
  }, [liveStartedAt]);

  const remaining =
    liveStartedAt != null && track?.duration_seconds
      ? track.duration_seconds - (nowSec - liveStartedAt)
      : null;
  const ending = remaining != null && remaining <= WARN_SECONDS;

  function handleDrop(e: React.DragEvent) {
    if (synced) return;
    e.preventDefault();
    setOver(false);
    const raw = e.dataTransfer.getData(DRAG_TYPE);
    const id = Number(raw);
    if (raw && !Number.isNaN(id)) onDropId?.(id);
  }

  return (
    <div
      className={`deck-panel ${primary ? "primary" : ""} ${track ? "" : "empty"} ${
        over ? "over" : ""
      } ${ending ? "ending" : ""}`}
      onDragOver={(e) => {
        if (synced) return;
        e.preventDefault();
        setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={handleDrop}
    >
      <div className="deck-top">
        <span className="deck-tag">DECK {index + 1}</span>
        {track && (
          <span
            className="deck-keybadge"
            style={{ background: color }}
            title={track.musical_key ?? undefined}
          >
            {track.camelot ?? "—"}
          </span>
        )}
        {primary && track && <span className="deck-master">MASTER</span>}
        {track && ending && playing && (
          <span className="deck-switch">SWITCH SOON</span>
        )}
        {track && !synced && (
          <button
            className="deck-x"
            onClick={onRemove}
            aria-label={`Eject deck ${index + 1}`}
          >
            ⏏
          </button>
        )}
      </div>

      {track ? (
        <>
          <div className="deck-body">
            <Platter track={track} playing={playing} size={118} />
            <div className="deck-info">
              <div className="deck-title">{track.title}</div>
              <div className="deck-artist">{track.artist ?? "Unknown artist"}</div>
              <div className="deck-readout">
                <span className="deck-bpm">
                  {track.bpm ? track.bpm.toFixed(1) : "—"}
                  <small> BPM</small>
                </span>
                {remaining != null ? (
                  <span className={`deck-time ${ending ? "warn" : ""}`} title="Time left (estimate)">
                    −{fmtTime(remaining)}
                  </span>
                ) : (
                  <span className="deck-time">{fmtTime(track.duration_seconds)}</span>
                )}
              </div>
              {synced ? (
                <div className={`deck-status ${playing ? "on" : ""}`}>
                  {playing ? "◉ On air" : "■ Cued"}
                </div>
              ) : (
                <button
                  className={`deck-play ${localPlaying ? "on" : ""}`}
                  onClick={() => setLocalPlaying((p) => !p)}
                >
                  {localPlaying ? "❚❚ Playing" : "▶ Paused"}
                </button>
              )}
            </div>
          </div>
          <Waveform seed={track.id} bars={60} className="deck-wave" color={color} />
        </>
      ) : (
        <div className="deck-drop">
          <span className="deck-drop-icon">{synced ? "◌" : "↧"}</span>
          <span>
            {synced ? "Waiting for a track…" : `Drop a track onto Deck ${index + 1}`}
          </span>
        </div>
      )}
    </div>
  );
}
