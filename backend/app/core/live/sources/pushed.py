"""A live source fed over HTTP instead of read from this machine's disk.

The hosted version can't see a visitor's files, so whatever runs on *their*
computer sends deck state here: the web page itself for Serato (it watches the
history folder the DJ picked), or the small Rekordbox helper script.
"""
from __future__ import annotations

import time
from collections.abc import Callable

from app.core.live.sources.base import LiveSource
from app.core.live.state import LiveSnapshot


class PushedSource(LiveSource):
    def __init__(self, name: str, *, clock: Callable[[], float] = time.monotonic):
        self.name = name
        self._clock = clock
        self._snapshot = LiveSnapshot(source=name, decks=[])
        self._last_push: float | None = None

    def push(self, snapshot: LiveSnapshot) -> None:
        self._snapshot = LiveSnapshot(source=self.name, decks=snapshot.decks)
        self._last_push = self._clock()

    def seconds_since_push(self) -> float | None:
        """How long ago the DJ's computer last reported, or None if never."""
        return None if self._last_push is None else self._clock() - self._last_push

    def poll(self) -> LiveSnapshot:
        return self._snapshot
