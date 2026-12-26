"""Manage live-sync sessions and resolve their deck state.

There is one session per workspace: a single one on a local install, one per
visitor on the hosted version. Sessions live in this process's memory, so the
hosted backend must run as a single worker. ``state()`` polls the source on
demand and resolves each reported deck to a library track, so a new integration
only has to implement a ``LiveSource``.
"""
from __future__ import annotations

import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.live import (
    LiveSource,
    NowPlayingFileSource,
    PushedSource,
    SeratoHistorySource,
    SimulatorSource,
)
from app.core.live.state import DeckSignal, LiveSnapshot
from app.models.track import Track
from app.repositories.track_repository import TrackRepository
from app.services.live.matcher import TrackMatcher
from app.services.recommendation_service import _to_features

# Read from this machine's disk, so they only make sense on a local install.
DISK_SOURCES = ("file", "serato")
# Reported over HTTP by the DJ's own computer.
PUSHED_SOURCES = ("serato_browser", "rekordbox")
SOURCE_KINDS = ("simulator", *DISK_SOURCES, *PUSHED_SOURCES)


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
    library_id: int | None
    # Matching scans every track, so it only reruns when a deck or a library
    # changes, not on every poll. Holds track ids; None means no match.
    match_key: tuple | None = None
    matched_ids: list[int | None] = field(default_factory=list)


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
    seconds_since_push: float | None = None


# Bounded so abandoned browser tabs can't grow memory forever.
_MAX_SESSIONS = 500
_SESSIONS: OrderedDict[str, ActiveSession] = OrderedDict()
_LOCK = threading.Lock()


def clear_sessions() -> None:
    with _LOCK:
        _SESSIONS.clear()


def _put(workspace: str, session: ActiveSession) -> ActiveSession:
    with _LOCK:
        _SESSIONS[workspace] = session
        _SESSIONS.move_to_end(workspace)
        while len(_SESSIONS) > _MAX_SESSIONS:
            _SESSIONS.popitem(last=False)
    return session


class LiveSessionService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TrackRepository(db)

    def start(
        self,
        *,
        source_kind: str,
        library_id: int | None = None,
        interval_seconds: float = 20.0,
        start_track_id: int | None = None,
        file_path: str | None = None,
    ) -> ActiveSession:
        if source_kind not in SOURCE_KINDS:
            raise UnknownSourceError(f"Unknown live source '{source_kind}'.")
        if source_kind in DISK_SOURCES and get_settings().hosted:
            raise UnknownSourceError(
                f"'{source_kind}' reads files on this server, so it is off online."
            )
        if source_kind in PUSHED_SOURCES:
            return self._pushed_session(source_kind)
        if library_id is None or self.repo.get_library_or_none(library_id) is None:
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

        return _put(
            self.repo.workspace,
            ActiveSession(source=source, source_kind=source_kind, library_id=library_id),
        )

    def _pushed_session(self, source_kind: str) -> ActiveSession:
        """The workspace's session for a pushed source, kept if already running
        so the page and the helper can start in either order."""
        current = self.current()
        if current is not None and current.source_kind == source_kind:
            return current
        return _put(
            self.repo.workspace,
            ActiveSession(
                source=PushedSource(source_kind), source_kind=source_kind, library_id=None
            ),
        )

    def push(self, source_kind: str, snapshot: LiveSnapshot) -> ActiveSession:
        """Record deck state reported by the DJ's own computer."""
        if source_kind not in PUSHED_SOURCES:
            raise UnknownSourceError(f"'{source_kind}' does not accept pushed state.")
        session = self._pushed_session(source_kind)
        assert isinstance(session.source, PushedSource)
        session.source.push(snapshot)
        return session

    def stop(self) -> None:
        with _LOCK:
            _SESSIONS.pop(self.repo.workspace, None)

    def current(self) -> ActiveSession | None:
        with _LOCK:
            return _SESSIONS.get(self.repo.workspace)

    def state(self) -> LiveState:
        session = self.current()
        if session is None:
            return LiveState(active=False)

        snapshot = session.source.poll()
        matched = self._match(session, snapshot)
        by_id = self.repo.get_many([i for i in matched if i is not None])
        decks = [
            ResolvedDeck(signal=sig, track=by_id.get(track_id) if track_id else None)
            for sig, track_id in zip(snapshot.decks, matched, strict=True)
        ]
        return LiveState(
            active=True,
            source_kind=session.source_kind,
            source_label=snapshot.source,
            library_id=session.library_id,
            decks=decks,
            seconds_since_push=(
                session.source.seconds_since_push()
                if isinstance(session.source, PushedSource)
                else None
            ),
        )

    def _match(self, session: ActiveSession, snapshot: LiveSnapshot) -> list[int | None]:
        key = (tuple(snapshot.decks), self.repo.workspace_version())
        if session.match_key == key:
            return session.matched_ids
        # The simulator reports library track_ids directly, so scope to its
        # library. Other sources report arbitrary tracks, so match across every
        # imported library for the best hit rate.
        if session.source_kind == "simulator":
            tracks = self.repo.list_tracks(library_id=session.library_id, limit=5000)
        else:
            tracks = self.repo.list_tracks(limit=50000) if snapshot.decks else []
        matcher = TrackMatcher(tracks)
        found = [matcher.match(sig) for sig in snapshot.decks]
        matched = [t.id if t is not None else None for t in found]
        session.match_key, session.matched_ids = key, matched
        return matched
