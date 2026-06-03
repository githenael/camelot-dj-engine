"use client";

import type { Track } from "@/lib/types";
import { camelotColor } from "@/lib/camelot";

// A jog-wheel / turntable platter: grooved disc with a key-colored center
// label, BPM readout, and a position marker that rotates while "playing".
export function Platter({
  track,
  playing,
  size = 128,
}: {
  track: Track;
  playing: boolean;
  size?: number;
}) {
  const color = camelotColor(track.camelot);
  return (
    <div
      className="platter"
      style={{ width: size, height: size, ["--key-color" as string]: color }}
    >
      <div className={`platter-disc ${playing ? "spin" : ""}`}>
        <span className="platter-marker" />
        <span className="vinyl-sheen" />
        <div className="platter-label">
          <span className="platter-bpm">{track.bpm ? track.bpm.toFixed(1) : "—"}</span>
          <span className="platter-key">{track.camelot ?? ""}</span>
          <span className="vinyl-hole" />
        </div>
      </div>
    </div>
  );
}
