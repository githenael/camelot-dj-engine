"""Track + library listing endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_workspace_db
from app.repositories.track_repository import TrackRepository
from app.schemas.track import LibraryOut, TrackOut
from app.services.recommendation_service import clear_index_cache

router = APIRouter(tags=["tracks"])


@router.get("/libraries", response_model=list[LibraryOut])
def list_libraries(db: Session = Depends(get_workspace_db)) -> list[LibraryOut]:
    repo = TrackRepository(db)
    counts = repo.track_counts_by_library()
    out = []
    for lib in repo.list_libraries():
        dto = LibraryOut.model_validate(lib)
        dto.track_count = counts.get(lib.id, 0)
        out.append(dto)
    return out


@router.delete("/libraries/{library_id}", status_code=204)
def delete_library(library_id: int, db: Session = Depends(get_workspace_db)) -> Response:
    repo = TrackRepository(db)
    if not repo.delete_library(library_id):
        raise HTTPException(status_code=404, detail="Library not found.")
    db.commit()
    clear_index_cache(library_id)
    return Response(status_code=204)


@router.get("/tracks", response_model=list[TrackOut])
def list_tracks(
    library_id: int | None = Query(default=None),
    search: str | None = Query(default=None, description="Match title or artist"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_workspace_db),
) -> list[TrackOut]:
    repo = TrackRepository(db)
    tracks = repo.list_tracks(
        library_id=library_id, search=search, limit=limit, offset=offset
    )
    return [TrackOut.model_validate(t) for t in tracks]


@router.get("/tracks/{track_id}", response_model=TrackOut)
def get_track(track_id: int, db: Session = Depends(get_workspace_db)) -> TrackOut:
    repo = TrackRepository(db)
    track = repo.get(track_id)
    if track is None:
        raise HTTPException(status_code=404, detail="Track not found.")
    return TrackOut.model_validate(track)
