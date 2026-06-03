"""A simulated live source: an auto-DJ that walks the library over time.

Useful as a zero-dependency demo (the booth visibly updates "live" with no DJ
hardware or software) and as a deterministic fixture for tests. It greedily
builds a set with the real recommendation engine, then exposes deck 1 (now
playing) and deck 2 (cued next) advancing one step every ``interval_seconds``.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field

from app.core.live.sources.base import LiveSource
from app.core.live.state import DeckSignal, LiveSnapshot
from app.core.recommendation import TrackFeatures, recommend


def build_sequence(
    features: list[TrackFeatures],
    *,
    start_id: int | None = None,
    length: int = 32,
) -> list[TrackFeatures]:
    """Greedily chain tracks into a coherent set using the transition scorer."""
    if not features:
        return []
    by_id = {f.id: f for f in features}
    current = by_id.get(start_id) if start_id is not None else features[0]
    if current is None:
        current = features[0]

    sequence = [current]
    used = {current.id}
    while len(sequence) < length:
        pool = [f for f in features if f.id not in used]
        if not pool:
            break
        recs = recommend(current, pool, limit=1)
        if not recs:
            break
        current = recs[0].track
        sequence.append(current)
        used.add(current.id)
    return sequence


def _signal(deck: int, f: TrackFeatures, *, playing: bool) -> DeckSignal:
    return DeckSignal(
        deck=deck,
        title=f.title,
        artist=f.artist,
        bpm=f.bpm,
        key=f.camelot,
        playing=playing,
        track_id=f.id,
    )


@dataclass
class SimulatorSource(LiveSource):
    sequence: list[TrackFeatures]
    interval_seconds: float = 20.0
    name: str = "simulator"
    clock: Callable[[], float] = time.monotonic
    started_at: float | None = field(default=None)

    def __post_init__(self) -> None:
        if self.started_at is None:
            self.started_at = self.clock()

    @classmethod
    def from_features(
        cls,
        features: list[TrackFeatures],
        *,
        start_id: int | None = None,
        interval_seconds: float = 20.0,
        length: int = 32,
        clock: Callable[[], float] = time.monotonic,
        started_at: float | None = None,
    ) -> SimulatorSource:
        seq = build_sequence(features, start_id=start_id, length=length)
        return cls(
            sequence=seq,
            interval_seconds=interval_seconds,
            clock=clock,
            started_at=started_at,
        )

    def step_index(self, now: float | None = None) -> int:
        if not self.sequence or self.interval_seconds <= 0:
            return 0
        now = self.clock() if now is None else now
        base = self.started_at if self.started_at is not None else now
        elapsed = max(0.0, now - base)
        return int(elapsed // self.interval_seconds)

    def poll(self) -> LiveSnapshot:
        n = len(self.sequence)
        if n == 0:
            return LiveSnapshot(source=self.name, decks=[])
        k = self.step_index() % n
        decks = [_signal(1, self.sequence[k], playing=True)]
        if n > 1:
            decks.append(_signal(2, self.sequence[(k + 1) % n], playing=False))
        return LiveSnapshot(source=self.name, decks=decks)
