"use client";

import type { RecommendationItem } from "@/lib/types";

const COMPONENT_LABELS: Record<keyof RecommendationItem["components"], string> = {
  harmonic: "Harmonic",
  bpm: "BPM",
  energy: "Energy",
  genre: "Genre",
};

function confidenceColor(c: number): string {
  if (c >= 75) return "var(--good)";
  if (c >= 50) return "var(--warn)";
  return "var(--bad)";
}

export function RecommendationCard({
  item,
  onCue,
  cueLabel = "Cue to deck",
  cueDisabled = false,
}: {
  item: RecommendationItem;
  onCue?: (track: RecommendationItem["track"]) => void;
  cueLabel?: string;
  cueDisabled?: boolean;
}) {
  const { track, confidence, components, reasons } = item;
  return (
    <div className="rec">
      <div className="rec-head">
        <div>
          <div className="track-title" style={{ fontSize: 16 }}>
            {track.title}
          </div>
          <div className="track-meta">
            <span>{track.artist ?? "Unknown artist"}</span>
            {track.bpm && <span className="pill">{Math.round(track.bpm)} BPM</span>}
            {track.camelot && <span className="pill">{track.camelot}</span>}
            {track.genre && <span className="pill">{track.genre}</span>}
            {track.energy && <span className="pill">Energy {track.energy}</span>}
          </div>
        </div>
        <div className="row" style={{ gap: 14, alignItems: "flex-start" }}>
          {onCue && (
            <button
              className="btn btn-sm"
              onClick={() => onCue(track)}
              disabled={cueDisabled}
              title="Load this track onto a deck and advance the mix"
            >
              {cueLabel}
            </button>
          )}
          <div className="confidence">
            <div className="num" style={{ color: confidenceColor(confidence) }}>
              {confidence}
            </div>
            <div className="lbl">confidence</div>
          </div>
        </div>
      </div>

      <div className="bars">
        {(
          Object.keys(COMPONENT_LABELS) as Array<
            keyof RecommendationItem["components"]
          >
        ).map((key) => (
          <div className="bar" key={key}>
            {COMPONENT_LABELS[key]}
            <div className="track">
              <div
                className="fill"
                style={{ width: `${Math.round(components[key] * 100)}%` }}
              />
            </div>
          </div>
        ))}
      </div>

      <ul className="reasons">
        {reasons.map((r, i) => (
          <li key={i}>{r}</li>
        ))}
      </ul>

      {track.comment && (
        <div className="muted" style={{ marginTop: 8 }}>
          “{track.comment}”
        </div>
      )}
    </div>
  );
}
