"""Recommendation use-case: load tracks, delegate to the pure engine, map back."""
from __future__ import annotations

import threading
from collections import OrderedDict
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core import recommendation as engine
from app.core.availability import is_available
from app.core.config import get_settings
from app.models.track import Track
from app.repositories.track_repository import TrackRepository


class TrackNotFoundError(LookupError):
    pass


@dataclass(frozen=True)
class _CachedIndex:
    version: tuple[str, int, int]
    index: engine.CandidateIndex
    file_paths: dict[int, str | None]


# One index per library, rebuilt only when the library's contents change. Bounded
# (least recently used goes first) because the hosted version sees many visitors.
_MAX_CACHED_INDEXES = 32
_INDEX_CACHE: OrderedDict[int, _CachedIndex] = OrderedDict()
_INDEX_LOCK = threading.Lock()


def clear_index_cache(library_id: int | None = None) -> None:
    """Drop one library's index (or all). Called after imports and deletes."""
    with _INDEX_LOCK:
        if library_id is None:
            _INDEX_CACHE.clear()
        else:
            _INDEX_CACHE.pop(library_id, None)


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

        cached = self._index_for(seed.library_id)
        weights = self._resolve_weights(weights, intent)

        recs, _stats = cached.index.top_k(
            _to_features(seed),
            limit,
            weights=weights,
            intent=intent,
            # You can't mix what you can't play: skip tracks whose file is missing.
            allow=lambda f: is_available(cached.file_paths.get(f.id)),
        )
        by_id = self.repo.get_many([r.track.id for r in recs])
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
        cached = self._index_for(primary.library_id)
        candidate_features = [
            f
            for f in cached.index.all_tracks()
            if is_available(cached.file_paths.get(f.id))
        ]

        weights = self._resolve_weights(None, intent)
        recs = engine.recommend_for_mix(
            mix, candidate_features, limit=limit, weights=weights
        )
        by_id = self.repo.get_many([r.track.id for r in recs])
        paired = [(by_id[r.track.id], r) for r in recs]
        return mix, active, paired

    def _index_for(self, library_id: int) -> _CachedIndex:
        """The library's candidate index, rebuilt only if the library changed."""
        version = self.repo.library_version(library_id)
        with _INDEX_LOCK:
            cached = _INDEX_CACHE.get(library_id)
            if cached is not None:
                _INDEX_CACHE.move_to_end(library_id)
        if cached is not None and cached.version == version:
            return cached
        tracks = self.repo.library_tracks(library_id)
        cached = _CachedIndex(
            version=version,
            index=engine.CandidateIndex(_to_features(t) for t in tracks),
            file_paths={t.id: t.file_path for t in tracks},
        )
        with _INDEX_LOCK:
            _INDEX_CACHE[library_id] = cached
            _INDEX_CACHE.move_to_end(library_id)
            while len(_INDEX_CACHE) > _MAX_CACHED_INDEXES:
                _INDEX_CACHE.popitem(last=False)
        return cached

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
