import type {
  ExportFormat,
  ImportSummary,
  Intent,
  Library,
  LiveStateResponse,
  MixRecommendationResponse,
  MixStateRequest,
  RecommendationResponse,
  SetPlanRequest,
  SetPlanResponse,
  StartLiveRequest,
  ServerMeta,
  Track,
} from "./types";
import { workspaceId } from "./workspace";

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

function apiFetch(url: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set("X-Camelot-Workspace", workspaceId());
  return fetch(url, { ...init, headers });
}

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

export async function getMeta(): Promise<ServerMeta> {
  return handle<ServerMeta>(await apiFetch(`${API_URL}/api/v1/meta`));
}

export async function importSample(): Promise<ImportSummary> {
  return handle<ImportSummary>(
    await apiFetch(`${API_URL}/api/v1/imports/sample`, { method: "POST" })
  );
}

/** With a `name`, replaces an earlier import of the same name and source. */
export async function importLibrary(
  file: File,
  source?: string,
  name?: string
): Promise<ImportSummary> {
  const form = new FormData();
  form.append("file", file);
  if (source) form.append("source", source);
  if (name) {
    form.append("name", name);
    form.append("replace", "true");
  }
  const res = await apiFetch(`${API_URL}/api/v1/imports`, {
    method: "POST",
    body: form,
  });
  return handle<ImportSummary>(res);
}

export async function listLibraries(): Promise<Library[]> {
  return handle<Library[]>(await apiFetch(`${API_URL}/api/v1/libraries`));
}

export async function deleteLibrary(id: number): Promise<void> {
  const res = await apiFetch(`${API_URL}/api/v1/libraries/${id}`, {
    method: "DELETE",
  });
  if (!res.ok && res.status !== 204) {
    throw new Error(`Could not delete library (${res.status}).`);
  }
}

export async function listTracks(search?: string): Promise<Track[]> {
  const url = new URL(`${API_URL}/api/v1/tracks`);
  if (search) url.searchParams.set("search", search);
  url.searchParams.set("limit", "500");
  return handle<Track[]>(await apiFetch(url.toString()));
}

export async function getRecommendations(
  trackId: number,
  limit = 5,
  intent?: Intent
): Promise<RecommendationResponse> {
  const url = new URL(`${API_URL}/api/v1/recommendations/${trackId}`);
  url.searchParams.set("limit", String(limit));
  if (intent) url.searchParams.set("intent", intent);
  return handle<RecommendationResponse>(await apiFetch(url.toString()));
}

export async function getMixRecommendations(
  body: MixStateRequest,
  signal?: AbortSignal
): Promise<MixRecommendationResponse> {
  const res = await apiFetch(`${API_URL}/api/v1/recommendations/mix`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return handle<MixRecommendationResponse>(res);
}

export async function planSet(
  body: SetPlanRequest,
  signal?: AbortSignal
): Promise<SetPlanResponse> {
  const res = await apiFetch(`${API_URL}/api/v1/sets/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return handle<SetPlanResponse>(res);
}

export async function startLiveSession(
  body: StartLiveRequest
): Promise<LiveStateResponse> {
  const res = await apiFetch(`${API_URL}/api/v1/live/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return handle<LiveStateResponse>(res);
}

export async function sendSeratoSession(
  bytes: ArrayBuffer
): Promise<LiveStateResponse> {
  return handle<LiveStateResponse>(
    await apiFetch(`${API_URL}/api/v1/live/serato-session`, {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream" },
      body: bytes,
    })
  );
}

export async function stopLiveSession(): Promise<LiveStateResponse> {
  return handle<LiveStateResponse>(
    await apiFetch(`${API_URL}/api/v1/live/stop`, { method: "POST" })
  );
}

export async function getLiveState(
  signal?: AbortSignal
): Promise<LiveStateResponse> {
  return handle<LiveStateResponse>(
    await apiFetch(`${API_URL}/api/v1/live/state`, { signal })
  );
}

export async function exportPlaylist(
  trackIds: number[],
  format: ExportFormat,
  name?: string
): Promise<void> {
  const res = await apiFetch(`${API_URL}/api/v1/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ track_ids: trackIds, format, name }),
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }

  const blob = await res.blob();
  const filename = parseFilename(res.headers.get("content-disposition"));
  const objectUrl = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(objectUrl);
}

function parseFilename(disposition: string | null): string {
  const match = disposition?.match(/filename="?([^"]+)"?/);
  return match?.[1] ?? "camelot-export";
}
