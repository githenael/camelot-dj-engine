from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.track import TrackOut


class StartLiveRequest(BaseModel):
    source: Literal["simulator", "file", "serato", "serato_browser", "rekordbox"] = "simulator"
    library_id: int | None = None  # required for every source that isn't pushed
    interval_seconds: float = Field(default=20.0, ge=2.0, le=600.0)
    start_track_id: int | None = None
    file_path: str | None = None


class PushedDeck(BaseModel):
    """One deck, in the same shape as the now-playing file contract."""

    deck: int = Field(default=1, ge=1, le=8)
    title: str | None = Field(default=None, max_length=512)
    artist: str | None = Field(default=None, max_length=512)
    bpm: float | None = None
    key: str | None = Field(default=None, max_length=32)
    playing: bool = True
    path: str | None = Field(default=None, max_length=2048)
    started_at: int | None = None


class PushLiveRequest(BaseModel):
    source: Literal["rekordbox"] = "rekordbox"
    decks: list[PushedDeck] = Field(default_factory=list, max_length=4)


class ReportedDeck(BaseModel):
    """What the source reported, before/independent of matching."""

    deck: int
    title: str | None = None
    artist: str | None = None
    bpm: float | None = None
    key: str | None = None
    playing: bool = True


class LiveDeckOut(BaseModel):
    deck: int
    playing: bool
    matched: bool
    started_at: int | None = None  # unix seconds the track went on-air
    reported: ReportedDeck
    track: TrackOut | None = None


class LiveStateResponse(BaseModel):
    active: bool
    source: str | None = None
    source_kind: str | None = None
    library_id: int | None = None
    decks: list[LiveDeckOut] = []
    # Pushed sources only: how long ago the DJ's computer last reported. None
    # until the first report arrives.
    seconds_since_push: float | None = None
