"""Set-planning use-case: resolve a library + start, then run the pure planner."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.availability import is_available
from app.core.planning import EnergyCurve, SetPlan, plan_set
from app.models.track import Track
from app.repositories.track_repository import TrackRepository
from app.services.recommendation_service import _to_features

DEFAULT_SEGMENT_SECONDS = 240.0  # assumed play time per track when duration unknown


class LibraryNotFoundError(LookupError):
    pass


class NoTracksError(ValueError):
    pass


class StartTrackError(LookupError):
    pass


@dataclass
class PlanResult:
    plan: SetPlan
    steps: list[tuple[Track, object]]  # (db track, SetStep)
    requested_minutes: int
    estimated_minutes: float


def _genre_match(genre: str | None, wanted: str) -> bool:
    if not genre:
        return False
    return wanted.strip().lower() in genre.lower()


class SetPlannerService:
    def __init__(self, db: Session):
        self.repo = TrackRepository(db)

    def plan(
        self,
        *,
        library_id: int,
        start_track_id: int | None = None,
        start_genre: str | None = None,
        end_genre: str | None = None,
        genre: str | None = None,
        min_bpm: float | None = None,
        max_bpm: float | None = None,
        duration_minutes: int = 60,
        curve: EnergyCurve = EnergyCurve.BUILD,
    ) -> PlanResult:
        if self.repo.get_library_or_none(library_id) is None:
            raise LibraryNotFoundError(f"Library {library_id} not found.")

        tracks = self.repo.list_tracks(library_id=library_id, limit=2000)
        if not tracks:
            raise NoTracksError("Library has no tracks to plan from.")

        tracks = self._filter_pool(tracks, genre, min_bpm, max_bpm)
        if not tracks:
            raise NoTracksError("No playable tracks match those BPM/genre filters.")

        start = self._resolve_start(tracks, library_id, start_track_id, start_genre)

        # Estimate how many tracks fit the requested duration.
        durations = [t.duration_seconds for t in tracks if t.duration_seconds]
        avg_seconds = sum(durations) / len(durations) if durations else DEFAULT_SEGMENT_SECONDS
        length = max(2, round(duration_minutes * 60 / avg_seconds))

        by_id = {t.id: t for t in tracks}
        plan = plan_set(
            _to_features(start),
            [_to_features(t) for t in tracks],
            length=length,
            curve=curve,
            end_genre=end_genre,
        )

        steps = [(by_id[s.track.id], s) for s in plan.steps]
        est_seconds = sum(
            (by_id[s.track.id].duration_seconds or avg_seconds) for s in plan.steps
        )
        return PlanResult(
            plan=plan,
            steps=steps,
            requested_minutes=duration_minutes,
            estimated_minutes=round(est_seconds / 60, 1),
        )

    def _filter_pool(
        self,
        tracks: list[Track],
        genre: str | None,
        min_bpm: float | None,
        max_bpm: float | None,
    ) -> list[Track]:
        """Restrict the candidate pool to playable tracks in the requested
        tempo band / genre. A BPM band drops tracks with unknown tempo (we can't
        promise they fit); availability filtering always applies."""
        lo = min_bpm if min_bpm is not None else 0.0
        hi = max_bpm if max_bpm is not None else float("inf")
        has_band = min_bpm is not None or max_bpm is not None

        pool: list[Track] = []
        for t in tracks:
            if not is_available(t.file_path):
                continue
            if has_band:
                if t.bpm is None or not (lo <= float(t.bpm) <= hi):
                    continue
            if genre and not _genre_match(t.genre, genre):
                continue
            pool.append(t)
        return pool

    def _resolve_start(
        self,
        tracks: list[Track],
        library_id: int,
        start_track_id: int | None,
        start_genre: str | None,
    ) -> Track:
        if start_track_id is not None:
            start = self.repo.get(start_track_id)
            if start is None or start.library_id != library_id:
                raise StartTrackError(f"Start track {start_track_id} not in this library.")
            return start

        if start_genre:
            matches = [t for t in tracks if _genre_match(t.genre, start_genre)]
            if matches:
                # open with the lowest-energy track of that genre
                return min(matches, key=lambda t: t.energy if t.energy is not None else 5)

        # default opener: the lowest-energy track in the library
        return min(tracks, key=lambda t: t.energy if t.energy is not None else 5)
