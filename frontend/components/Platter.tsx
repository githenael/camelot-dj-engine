"use client";

import type { Track } from "@/lib/types";
import { KeyBullet } from "@/components/KeyBullet";

/** The record on a deck. It turns while the track is playing. */
export function Platter({ track, playing }: { track: Track; playing: boolean }) {
  return (
    <div className="platter">
      <svg viewBox="0 0 100 100" className={playing ? "spin" : ""} aria-hidden="true">
        <circle cx="50" cy="50" r="50" fill="var(--ink)" />
        <g fill="none" stroke="var(--paper)" strokeOpacity="0.28">
          <circle cx="50" cy="50" r="44" />
          <circle cx="50" cy="50" r="38" />
          <circle cx="50" cy="50" r="32" />
        </g>
        <path d="M50 4v18" stroke="var(--paper)" strokeWidth="4" />
      </svg>
      <KeyBullet camelot={track.camelot} title={track.musical_key ?? undefined} />
    </div>
  );
}
