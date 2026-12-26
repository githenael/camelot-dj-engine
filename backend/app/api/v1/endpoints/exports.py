"""Export endpoint: render selected tracks into a Rekordbox XML or Serato crate."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_workspace_db
from app.schemas.export import ExportRequest
from app.services.export import ExportService, NoTracksError

router = APIRouter(prefix="/export", tags=["export"])


@router.post("")
def export_playlist(req: ExportRequest, db: Session = Depends(get_workspace_db)) -> Response:
    service = ExportService(db)
    try:
        result = service.export(req.track_ids, req.format, req.name)
    except NoTracksError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return Response(
        content=result.content,
        media_type=result.media_type,
        headers={"Content-Disposition": f'attachment; filename="{result.filename}"'},
    )
