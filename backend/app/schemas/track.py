"""Track / library / import DTOs."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.availability import is_available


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
    # Read from the ORM to compute `available`, but never serialized back out.
    file_path: str | None = Field(default=None, exclude=True)
    # Whether the underlying audio file currently resolves on disk.
    available: bool = True

    @model_validator(mode="after")
    def _resolve_available(self) -> TrackOut:
        self.available = is_available(self.file_path)
        return self


class LibraryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    source: str
    created_at: datetime
    track_count: int = 0


class ImportSummary(BaseModel):
    library: LibraryOut
    tracks_imported: int
    tracks_skipped: int
    warnings: list[str] = []


class LocalImportRequest(BaseModel):
    path: str
    source: str | None = None
    name: str | None = None
