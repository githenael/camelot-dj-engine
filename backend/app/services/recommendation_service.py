"""Recommendation use-case: load tracks, delegate to the pure engine, map back."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core import recommendation as engine
from app.core.config import get_settings
from app.models.track import Track
from app.repositories.track_repository import TrackRepository


class TrackNotFoundError(LookupError):
    pass


class RecommendationService:
    def __init__(self, db: Session):
        self.repo = TrackRepository(db)
        self.settings = get_settings()

    def recommend_next(
        self,
        track_id: int,
        *,
        limit: int = 5,
        weights: engine.Weights | None = None,
        intent: engine.Intent | None = None,
    ) -> tuple[Track, list[tuple[Track, engine.Recommendation]]]:
        seed = self.repo.get(track_id)
        if seed is None:
            raise TrackNotFoundError(f"Track {track_id} not found.")

        candidates = self.repo.candidate_pool(seed)
        seed_features = _to_features(seed)
        candidate_features = [_to_features(c) for c in candidates]
        by_id = {c.id: c for c in candidates}

        # Precedence: explicit weights win; otherwise an intent profile supplies
        # weights; otherwise fall back to the configured defaults.
        if weights is None and intent is None:
            weights = engine.Weights(
                bpm=self.settings.weight_bpm,
                harmonic=self.settings.weight_harmonic,
                energy=self.settings.weight_energy,
                genre=self.settings.weight_genre,
            )

        recs = engine.recommend(
            seed_features,
            candidate_features,
            limit=limit,
            weights=weights,
            intent=intent,
        )
        paired = [(by_id[r.track.id], r) for r in recs]
        return seed, paired


def _to_features(track: Track) -> engine.TrackFeatures:
    return engine.TrackFeatures(
        id=track.id,
        title=track.title,
        artist=track.artist,
        bpm=float(track.bpm) if track.bpm is not None else None,
        camelot=track.camelot,
        energy=track.energy,
        genre=track.genre,
    )
