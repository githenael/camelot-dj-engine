"""Recommendation use-case: load tracks, delegate to the pure engine, map back."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core import recommendation as engine
from app.core.availability import is_available
from app.core.config import get_settings
from app.models.track import Track
from app.repositories.track_repository import TrackRepository


def _playable(tracks: list[Track]) -> list[Track]:
    """Drop tracks whose audio file is missing — you can't mix what you can't play."""
    return [t for t in tracks if is_available(t.file_path)]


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

        candidates = _playable(self.repo.candidate_pool(seed))
        seed_features = _to_features(seed)
        candidate_features = [_to_features(c) for c in candidates]
        by_id = {c.id: c for c in candidates}

        weights = self._resolve_weights(weights, intent)

        recs = engine.recommend(
            seed_features,
            candidate_features,
            limit=limit,
            weights=weights,
            intent=intent,
        )
        paired = [(by_id[r.track.id], r) for r in recs]
        return seed, paired

    def recommend_for_mixstate(
        self,
        active_track_ids: list[int],
        *,
        intent: engine.Intent | None = None,
        limit: int = 5,
        target_bpm: float | None = None,
        target_camelot: str | None = None,
        target_energy: int | None = None,
    ) -> tuple[engine.MixState, list[Track], list[tuple[Track, engine.Recommendation]]]:
        """Recommend the next track given a live ``MixState`` (1-4 active decks).

        The candidate pool is drawn from the primary deck's library. All active
        decks are excluded from the results.
        """
        active: list[Track] = []
        for tid in active_track_ids:
            track = self.repo.get(tid)
            if track is None:
                raise TrackNotFoundError(f"Track {tid} not found.")
            active.append(track)

        mix = engine.MixState(
            active_tracks=[
                engine.ActiveTrack(features=_to_features(t), deck=i + 1)
                for i, t in enumerate(active)
            ],
            intent=intent,
            target_bpm=target_bpm,
            target_camelot=target_camelot,
            target_energy=target_energy,
        )

        primary = active[-1]  # highest deck supplies the candidate library
        candidates = _playable(self.repo.candidate_pool(primary))
        candidate_features = [_to_features(c) for c in candidates]
        by_id = {c.id: c for c in candidates}

        weights = self._resolve_weights(None, intent)
        recs = engine.recommend_for_mix(
            mix, candidate_features, limit=limit, weights=weights
        )
        paired = [(by_id[r.track.id], r) for r in recs]
        return mix, active, paired

    def _resolve_weights(
        self,
        weights: engine.Weights | None,
        intent: engine.Intent | None,
    ) -> engine.Weights | None:
        """Explicit weights win; else an intent profile supplies them; else the
        configured defaults (``None`` lets the engine apply an intent profile)."""
        if weights is not None or intent is not None:
            return weights
        return engine.Weights(
            bpm=self.settings.weight_bpm,
            harmonic=self.settings.weight_harmonic,
            energy=self.settings.weight_energy,
            genre=self.settings.weight_genre,
        )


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
