"use client";

import { useState } from "react";
import type { Track } from "@/lib/types";
import { camelotColor } from "@/lib/camelot";
import { Platter } from "@/components/Platter";
import { Waveform } from "@/components/Waveform";

export const DRAG_TYPE = "text/plain";

function fmtTime(s: number | null): string {
  if (s == null) return "--:--";
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

export function Deck({
  index,
  track,
  primary = false,
  onRemove,
  onDropId,
}: {
  index: number;
  track: Track | null;
  primary?: boolean;
  onRemove: () => void;
  onDropId: (id: number) => void;
}) {
  const [over, setOver] = useState(false);
  const [playing, setPlaying] = useState(true);
  const color = track ? camelotColor(track.camelot) : undefined;

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setOver(false);
    const raw = e.dataTransfer.getData(DRAG_TYPE);
    const id = Number(raw);
    if (raw && !Number.isNaN(id)) onDropId(id);
  }

  return (
    <div
      className={`deck-panel ${primary ? "primary" : ""} ${track ? "" : "empty"} ${
        over ? "over" : ""
      }`}
      onDragOver={(e) => {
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
        {track && (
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
                <span className="deck-time">{fmtTime(track.duration_seconds)}</span>
              </div>
              <button
                className={`deck-play ${playing ? "on" : ""}`}
                onClick={() => setPlaying((p) => !p)}
              >
                {playing ? "❚❚ Playing" : "▶ Paused"}
              </button>
            </div>
          </div>
          <Waveform seed={track.id} bars={60} className="deck-wave" color={color} />
        </>
      ) : (
        <div className="deck-drop">
          <span className="deck-drop-icon">↧</span>
          <span>Drop a track onto Deck {index + 1}</span>
        </div>
      )}
    </div>
  );
}
