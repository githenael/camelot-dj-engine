"""Manage the single active live-sync session and resolve its deck state.

The active session is held in a module-level slot (one live set per running
backend, which matches the single-DJ desktop use case). ``state()`` polls the
source on demand and resolves each reported deck to a library track — so a future
Rekordbox/Serato bridge only has to implement a ``LiveSource``.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.live import (
    LiveSource,
    NowPlayingFileSource,
    SeratoHistorySource,
    SimulatorSource,
)
from app.core.live.state import DeckSignal
from app.models.track import Track
from app.repositories.track_repository import TrackRepository
from app.services.live.matcher import TrackMatcher
from app.services.recommendation_service import _to_features

SOURCE_KINDS = ("simulator", "file", "serato")


class LibraryNotFoundError(LookupError):
    pass


class NoTracksError(ValueError):
    pass


class UnknownSourceError(ValueError):
    pass


@dataclass
class ActiveSession:
    source: LiveSource
    source_kind: str
    library_id: int


@dataclass
class ResolvedDeck:
    signal: DeckSignal
    track: Track | None


@dataclass
class LiveState:
    active: bool
    source_kind: str | None = None
    source_label: str | None = None
    library_id: int | None = None
    decks: list[ResolvedDeck] | None = None


# One active session per process (single-DJ desktop model).
_ACTIVE: ActiveSession | None = None


class LiveSessionService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TrackRepository(db)

    def start(
        self,
        *,
        source_kind: str,
        library_id: int,
        interval_seconds: float = 20.0,
        start_track_id: int | None = None,
        file_path: str | None = None,
    ) -> ActiveSession:
        global _ACTIVE
        if source_kind not in SOURCE_KINDS:
            raise UnknownSourceError(f"Unknown live source '{source_kind}'.")
        if self.repo.get_library_or_none(library_id) is None:
            raise LibraryNotFoundError(f"Library {library_id} not found.")

        if source_kind == "simulator":
            tracks = self.repo.list_tracks(library_id=library_id, limit=2000)
            if not tracks:
                raise NoTracksError("Library has no tracks to simulate.")
            features = [_to_features(t) for t in tracks]
            source: LiveSource = SimulatorSource.from_features(
                features,
                start_id=start_track_id,
                interval_seconds=interval_seconds,
            )
        elif source_kind == "serato":
            # file_path optionally overrides the History/Sessions directory.
            source = SeratoHistorySource(file_path or None)
        else:  # "file"
            path = file_path or str(Path(get_settings().data_dir) / "now_playing.json")
            source = NowPlayingFileSource(path)

        _ACTIVE = ActiveSession(
            source=source, source_kind=source_kind, library_id=library_id
        )
        return _ACTIVE

    def stop(self) -> None:
        global _ACTIVE
        _ACTIVE = None

    @staticmethod
    def current() -> ActiveSession | None:
        return _ACTIVE

    def state(self) -> LiveState:
        session = _ACTIVE
        if session is None:
            return LiveState(active=False)

        snapshot = session.source.poll()
        # The simulator reports library track_ids directly, so scope to its
        # library. External sources (serato/file) report arbitrary tracks, so
        # match across every imported library for the best hit rate.
        if session.source_kind == "simulator":
            tracks = self.repo.list_tracks(library_id=session.library_id, limit=5000)
        else:
            tracks = self.repo.list_tracks(limit=50000)
        matcher = TrackMatcher(tracks)
        decks = [
            ResolvedDeck(signal=sig, track=matcher.match(sig)) for sig in snapshot.decks
        ]
        return LiveState(
            active=True,
            source_kind=session.source_kind,
            source_label=snapshot.source,
            library_id=session.library_id,
            decks=decks,
        )
