"""Library import endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.repositories.track_repository import TrackRepository
from app.schemas.track import ImportSummary, LibraryOut, LocalImportRequest
from app.services.ingestion import IngestionService, UnsupportedFormatError
from app.services.parsers import ParseResult
from app.services.recommendation_service import clear_index_cache

router = APIRouter(prefix="/imports", tags=["imports"])


@router.post("", response_model=ImportSummary, status_code=201)
async def import_library(
    file: UploadFile = File(...),
    source: str | None = Form(
        default=None, description="rekordbox | serato (auto-detected if omitted)"
    ),
    name: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> ImportSummary:
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    service = IngestionService(db)
    try:
        library_id, parsed = service.import_library(
            raw, filename=file.filename, source=source, name=name
        )
    except UnsupportedFormatError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return _commit_and_summarize(db, library_id, parsed)


@router.post("/local", response_model=ImportSummary, status_code=201)
def import_local(req: LocalImportRequest, db: Session = Depends(get_db)) -> ImportSummary:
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
