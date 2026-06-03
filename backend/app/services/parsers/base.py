"""Parser interface and shared domain objects.

Each concrete parser converts a raw export (bytes) into ``ParsedTrack`` records
plus warnings. Parsers do NOT touch the database — ingestion handles persistence.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.core.music_theory import normalize_key


@dataclass
class ParsedTrack:
    title: str
    artist: str | None = None
    album: str | None = None
    genre: str | None = None
    bpm: float | None = None
    musical_key: str | None = None
    camelot: str | None = None
    energy: int | None = None
    duration_seconds: int | None = None
    year: int | None = None
    comment: str | None = None
    source_track_id: str | None = None
    file_path: str | None = None

    def finalize(self) -> ParsedTrack:
        """Derive normalized fields (Camelot, energy proxy) after raw parsing."""
        if self.camelot is None:
            self.camelot = normalize_key(self.musical_key)
        if self.energy is None:
            self.energy = derive_energy(self.bpm)
        return self


@dataclass
class ParsedPlaylist:
    name: str
    # references the source_track_id of member tracks, in order
    track_source_ids: list[str] = field(default_factory=list)


@dataclass
class ParseResult:
    name: str
    tracks: list[ParsedTrack] = field(default_factory=list)
    playlists: list[ParsedPlaylist] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class LibraryParser(ABC):
    """Strategy interface for a specific export format."""

    source: str  # "rekordbox" | "serato"

    @abstractmethod
    def can_parse(self, raw: bytes, filename: str | None) -> bool:
        """Cheap sniff: does this parser recognize the payload?"""

    @abstractmethod
    def parse(self, raw: bytes, filename: str | None = None) -> ParseResult:
        ...


def derive_energy(bpm: float | None) -> int | None:
    """A simple 1..10 energy proxy from tempo when no energy/rating is exported.

    Maps a typical 60–180 BPM range onto 1..10. This keeps energy-progression
    scoring functional even for libraries lacking an energy field.
    """
    if not bpm:
        return None
    lo, hi = 60.0, 180.0
    clamped = max(lo, min(hi, bpm))
    scaled = (clamped - lo) / (hi - lo)  # 0..1
    return max(1, min(10, round(scaled * 9) + 1))
