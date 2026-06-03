"""Track / library / import DTOs."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TrackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    library_id: int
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


class LibraryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    source: str
    created_at: datetime


class ImportSummary(BaseModel):
    library: LibraryOut
    tracks_imported: int
    tracks_skipped: int
    warnings: list[str] = []


class LocalImportRequest(BaseModel):
    path: str
    source: str | None = None
    name: str | None = None
