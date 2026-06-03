"""Pure data model for live deck awareness (no I/O, no DB).

A ``LiveSource`` observes "what's playing" somewhere (a DJ app, a CDJ network, a
simulator) and reports it as a :class:`LiveSnapshot` of :class:`DeckSignal`s.
Signals are *identity* (title/artist/bpm/key) plus an optional ``track_id`` hint
when the source already knows the library track. Resolving a signal to a stored
track is the matcher's job, keeping sources independent of the database.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DeckSignal:
    deck: int
    title: str | None = None
    artist: str | None = None
    bpm: float | None = None
    key: str | None = None  # camelot or musical key as reported by the source
    playing: bool = True
    track_id: int | None = None  # set when the source already knows the track
    path: str | None = None  # file path as reported (best match key when present)
    started_at: int | None = None  # unix seconds the track went on-air (for countdown)


@dataclass(frozen=True)
class LiveSnapshot:
    source: str = "unknown"
    decks: list[DeckSignal] = field(default_factory=list)

    def active(self) -> list[DeckSignal]:
        return [d for d in self.decks if d.title or d.track_id is not None]
