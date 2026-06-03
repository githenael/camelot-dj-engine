import type { Library, LiveSourceKind, Track } from "./types";

/** Retry transient failures while the desktop sidecar boots. */
export async function fetchWithRetry<T>(
  fn: () => Promise<T>,
  attempts = 6,
  baseDelayMs = 350
): Promise<T> {
  let last: unknown;
  for (let i = 0; i < attempts; i++) {
    try {
      return await fn();
    } catch (e) {
      last = e;
      if (i < attempts - 1) {
        await new Promise((r) => setTimeout(r, baseDelayMs * (i + 1)));
      }
    }
  }
  throw last;
}

/** Pick a library for live sync / set planning (prefer the active DJ source). */
export function pickLibraryId(
  libraries: Library[],
  tracks: Track[],
  source: LiveSourceKind = "serato"
): number | null {
  if (libraries.length > 0) {
    const match = libraries.find((l) => l.source === source);
    return (match ?? libraries[0]).id;
  }
  return tracks[0]?.library_id ?? null;
}
