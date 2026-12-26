export interface Track {
  id: number;
  library_id: number;
  title: string;
  artist: string | null;
  album: string | null;
  genre: string | null;
  bpm: number | null;
  musical_key: string | null;
  camelot: string | null;
  energy: number | null;
  duration_seconds: number | null;
  year: number | null;
  comment: string | null;
  available: boolean;
}

export type Intent =
  | "build_energy"
  | "maintain_vibe"
  | "switch_genres"
  | "cool_down";

export type ExportFormat = "rekordbox" | "serato";

export interface Library {
  id: number;
  name: string;
  source: string;
  created_at: string;
  track_count: number;
}

export interface ImportSummary {
  library: Library;
  tracks_imported: number;
  tracks_skipped: number;
  warnings: string[];
}

export interface ScoreComponents {
  bpm: number;
  harmonic: number;
  energy: number;
  genre: number;
}

export interface RecommendationItem {
  track: Track;
  confidence: number;
  score: number;
  components: ScoreComponents;
  reasons: string[];
}

export interface RecommendationResponse {
  seed: Track;
  recommendations: RecommendationItem[];
}

export interface MixAnchor {
  bpm: number | null;
  camelot: string | null;
  energy: number | null;
  genre: string | null;
}

export interface MixStateRequest {
  active_track_ids: number[];
  intent?: Intent;
  limit?: number;
  target_bpm?: number;
  target_camelot?: string;
  target_energy?: number;
}

export interface MixRecommendationResponse {
  active_tracks: Track[];
  anchor: MixAnchor;
  intent: Intent | null;
  recommendations: RecommendationItem[];
}

export interface ServerMeta {
  hosted: boolean;
  retention_days: number | null;
}

export type LiveSourceKind =
  | "simulator"
  | "file"
  | "serato"
  | "serato_browser"
  | "rekordbox";

export interface StartLiveRequest {
  source: LiveSourceKind;
  library_id?: number;
  interval_seconds?: number;
  start_track_id?: number;
  file_path?: string;
}

export interface ReportedDeck {
  deck: number;
  title: string | null;
  artist: string | null;
  bpm: number | null;
  key: string | null;
  playing: boolean;
}

export interface LiveDeck {
  deck: number;
  playing: boolean;
  matched: boolean;
  started_at: number | null;
  reported: ReportedDeck;
  track: Track | null;
}

export interface LiveStateResponse {
  active: boolean;
  source: string | null;
  source_kind: LiveSourceKind | null;
  library_id: number | null;
  decks: LiveDeck[];
  seconds_since_push: number | null;
}

export type EnergyCurve = "build" | "peak" | "wave" | "cooldown" | "steady";

export interface SetPlanRequest {
  library_id: number;
  start_track_id?: number;
  start_genre?: string;
  end_genre?: string;
  genre?: string;
  min_bpm?: number;
  max_bpm?: number;
  duration_minutes?: number;
  curve?: EnergyCurve;
}

export interface TransitionOut {
  confidence: number;
  score: number;
  components: ScoreComponents;
  reasons: string[];
}

export interface SetStep {
  position: number;
  track: Track;
  target_energy: number;
  transition: TransitionOut | null;
}

export interface SetPlanResponse {
  curve: EnergyCurve;
  requested_minutes: number;
  estimated_minutes: number;
  track_count: number;
  score: number;
  steps: SetStep[];
}
