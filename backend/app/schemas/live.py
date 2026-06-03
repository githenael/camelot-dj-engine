from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.track import TrackOut


class StartLiveRequest(BaseModel):
    source: Literal["simulator", "file", "serato"] = "simulator"
    library_id: int
    interval_seconds: float = Field(default=20.0, ge=2.0, le=600.0)
    start_track_id: int | None = None
    file_path: str | None = None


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
