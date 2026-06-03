"""Domain data structures for the recommendation engine (pure, no I/O)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TrackFeatures:
    """The minimal view of a track the engine needs to score it."""

    id: int
    title: str
    artist: str | None = None
    bpm: float | None = None
    camelot: str | None = None
    energy: int | None = None
    genre: str | None = None


@dataclass(frozen=True)
class ScoreBreakdown:
    bpm: float
    harmonic: float
    energy: float
    genre: float


@dataclass
class Recommendation:
    track: TrackFeatures
    confidence: int  # 0..100
    score: float  # 0..1
    components: ScoreBreakdown
    reasons: list[str] = field(default_factory=list)
