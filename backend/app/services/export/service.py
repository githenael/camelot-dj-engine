"""Export use-case: load chosen tracks and render a DJ-friendly file."""
from __future__ import annotations

import re

from sqlalchemy.orm import Session

from app.repositories.track_repository import TrackRepository
from app.services.export.base import ExportFormat, ExportResult
from app.services.export.rekordbox_xml import build_rekordbox_xml
from app.services.export.serato_crate import build_serato_crate_export


class NoTracksError(ValueError):
    pass


class ExportService:
    def __init__(self, db: Session):
        self.repo = TrackRepository(db)

    def export(
        self,
        track_ids: list[int],
        fmt: ExportFormat,
        name: str | None = None,
    ) -> ExportResult:
        # Preserve the caller's order; skip ids that don't resolve.
        tracks = [t for t in (self.repo.get(i) for i in track_ids) if t is not None]
        if not tracks:
            raise NoTracksError("No matching tracks to export.")

        name = (name or "Camelot Mix").strip() or "Camelot Mix"
        stem = _safe_filename(name)

        if fmt == ExportFormat.REKORDBOX:
            return ExportResult(
                filename=f"{stem}.xml",
                media_type="application/xml",
                content=build_rekordbox_xml(tracks, name),
            )
        if fmt == ExportFormat.SERATO:
            return ExportResult(
                filename=f"{stem}.crate",
                media_type="application/octet-stream",
                content=build_serato_crate_export(tracks),
            )
        raise ValueError(f"Unsupported export format: {fmt}")  # pragma: no cover


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^\w \-]+", "", name).strip()
    return cleaned or "Camelot Mix"
