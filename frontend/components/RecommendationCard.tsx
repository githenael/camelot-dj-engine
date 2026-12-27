"use client";

import type { RecommendationItem } from "@/lib/types";
import { facts } from "@/lib/facts";
import { KeyBullet } from "@/components/KeyBullet";

const COMPONENT_LABELS: Record<keyof RecommendationItem["components"], string> = {
  harmonic: "Key",
  bpm: "BPM",
  energy: "Energy",
  genre: "Genre",
};

/** One suggestion, on its own branch off the track that's playing (see .route). */
export function RecommendationCard({ item }: { item: RecommendationItem }) {
  const { track, confidence, components, reasons } = item;
  return (
    <li className="stop branch">
      <KeyBullet camelot={track.camelot} title={track.musical_key ?? undefined} />
      <div className="stop-head">
        <div>
          <h3>{track.title}</h3>
          <p className="who">{track.artist ?? "Unknown artist"}</p>
          <p className="who">{facts(track)}</p>
        </div>
        <p className="score">
          <b>{confidence}</b> confidence
        </p>
      </div>

      <dl className="bars">
        {(Object.keys(COMPONENT_LABELS) as Array<keyof typeof COMPONENT_LABELS>).map(
          (key) => (
            <div key={key}>
              <dt>{COMPONENT_LABELS[key]}</dt>
              <dd aria-label={`${Math.round(components[key] * 100)} out of 100`}>
                <span style={{ width: `${Math.round(components[key] * 100)}%` }} />
              </dd>
            </div>
          )
        )}
      </dl>

      <ul className="reasons">
        {reasons.map((r, i) => (
          <li key={i}>{r}</li>
        ))}
      </ul>

      {track.comment && <p className="who">“{track.comment}”</p>}
    </li>
  );
}
