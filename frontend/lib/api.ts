import type {
  ImportSummary,
  RecommendationResponse,
  Track,
} from "./types";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function importLibrary(
  file: File,
  source?: string
): Promise<ImportSummary> {
  const form = new FormData();
  form.append("file", file);
  if (source) form.append("source", source);
  const res = await fetch(`${API_URL}/api/v1/imports`, {
    method: "POST",
    body: form,
  });
  return handle<ImportSummary>(res);
}

export async function listTracks(search?: string): Promise<Track[]> {
  const url = new URL(`${API_URL}/api/v1/tracks`);
  if (search) url.searchParams.set("search", search);
  url.searchParams.set("limit", "500");
  return handle<Track[]>(await fetch(url.toString()));
}

export async function getRecommendations(
  trackId: number,
  limit = 5
): Promise<RecommendationResponse> {
  const url = new URL(`${API_URL}/api/v1/recommendations/${trackId}`);
  url.searchParams.set("limit", String(limit));
  return handle<RecommendationResponse>(await fetch(url.toString()));
}
