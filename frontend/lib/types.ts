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
