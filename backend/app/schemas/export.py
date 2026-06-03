"""Export request DTO."""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.services.export.base import ExportFormat


class ExportRequest(BaseModel):
    track_ids: list[int] = Field(min_length=1)
    format: ExportFormat
    name: str | None = Field(default=None, max_length=200)
