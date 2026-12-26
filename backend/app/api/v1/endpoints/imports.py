"""Library import endpoint."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_workspace_db, local_only
from app.core.config import get_settings
from app.repositories.track_repository import TrackRepository
from app.schemas.track import ImportSummary, LibraryOut, LocalImportRequest
from app.services.ingestion import (
    IngestionService,
    TooManyLibrariesError,
    UnsupportedFormatError,
)
from app.services.parsers import ParseResult
from app.services.recommendation_service import clear_index_cache

router = APIRouter(prefix="/imports", tags=["imports"])

SAMPLE_CRATE = Path(__file__).resolve().parents[3] / "data" / "sample_crate.xml"
SAMPLE_NAME = "Sample crate"


@router.post("", response_model=ImportSummary, status_code=201)
async def import_library(
    file: UploadFile = File(...),
    source: str | None = Form(
        default=None, description="rekordbox | serato (auto-detected if omitted)"
    ),
    name: str | None = Form(default=None),
    replace: bool = Form(
        default=False, description="Replace an earlier import with the same name and source"
    ),
    db: Session = Depends(get_workspace_db),
) -> ImportSummary:
    settings = get_settings()
    if settings.hosted and (file.size or 0) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413, detail=f"Libraries over {settings.max_upload_mb} MB don't fit here."
        )
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    service = IngestionService(db)
    try:
        library_id, parsed = service.import_library(
            raw, filename=file.filename, source=source, name=name, replace=replace
        )
    except UnsupportedFormatError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except TooManyLibrariesError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return _commit_and_summarize(db, library_id, parsed)


@router.post("/sample", response_model=ImportSummary, status_code=201)
def import_sample(db: Session = Depends(get_workspace_db)) -> ImportSummary:
    """Load the bundled crate of made-up tracks. Safe to call twice."""
    library_id, parsed = IngestionService(db).import_library(
        SAMPLE_CRATE.read_bytes(),
        filename=SAMPLE_CRATE.name,
        source="rekordbox",
        name=SAMPLE_NAME,
        replace=True,
    )
    return _commit_and_summarize(db, library_id, parsed)


@router.post(
    "/local",
    response_model=ImportSummary,
    status_code=201,
    dependencies=[Depends(local_only)],
)
def import_local(req: LocalImportRequest, db: Session = Depends(get_workspace_db)) -> ImportSummary:
    """Import from a path on the machine running the backend (local-first).

    Accepts a Rekordbox XML / Serato file, or a folder containing ``_Serato_``.
    No audio is read or moved - only library metadata.
    """
    service = IngestionService(db)
    try:
        library_id, parsed = service.import_local_path(
            req.path, source=req.source, name=req.name
        )
    except UnsupportedFormatError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return _commit_and_summarize(db, library_id, parsed)


def _commit_and_summarize(
    db: Session, library_id: int, parsed: ParseResult
) -> ImportSummary:
    db.commit()
    clear_index_cache(library_id)
    repo = TrackRepository(db)
    library_out = LibraryOut.model_validate(repo.get_library_or_none(library_id))
    library_out.track_count = repo.track_counts_by_library().get(library_id, 0)
    return ImportSummary(
        library=library_out,
        tracks_imported=len(parsed.tracks),
        tracks_skipped=len([w for w in parsed.warnings if w.startswith("Skipped")]),
        warnings=parsed.warnings[:50],
    )
