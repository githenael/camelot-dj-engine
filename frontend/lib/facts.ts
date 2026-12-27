import type { Track } from "@/lib/types";

/** "122 BPM, Afro House, energy 6", leaving out whatever isn't known. */
export function facts(t: Pick<Track, "bpm" | "genre" | "energy">): string {
  return [
    t.bpm && `${Math.round(t.bpm)} BPM`,
    t.genre,
    t.energy && `energy ${t.energy}`,
  ]
    .filter(Boolean)
    .join(", ");
}
