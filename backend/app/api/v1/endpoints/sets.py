"""Set-planning endpoint: build a full set journey."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_workspace_db
from app.schemas.recommendation import ScoreComponents
from app.schemas.setplan import (
    SetPlanRequest,
    SetPlanResponse,
    SetStepOut,
    TransitionOut,
)
from app.schemas.track import TrackOut
from app.services.set_planner_service import (
    LibraryNotFoundError,
    NoTracksError,
    SetPlannerService,
    StartTrackError,
)

router = APIRouter(prefix="/sets", tags=["sets"])


@router.post("/plan", response_model=SetPlanResponse)
def plan_set(body: SetPlanRequest, db: Session = Depends(get_workspace_db)) -> SetPlanResponse:
    """Plan a set: start genre/track -> end genre over a duration + energy curve."""
    service = SetPlannerService(db)
    try:
        result = service.plan(
            library_id=body.library_id,
            start_track_id=body.start_track_id,
            start_genre=body.start_genre,
            end_genre=body.end_genre,
            genre=body.genre,
            min_bpm=body.min_bpm,
            max_bpm=body.max_bpm,
            duration_minutes=body.duration_minutes,
            curve=body.curve,
        )
    except (LibraryNotFoundError, StartTrackError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoTracksError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    steps = []
    for i, (track, step) in enumerate(result.steps):
        transition = None
        if step.transition is not None:
            rec = step.transition
            transition = TransitionOut(
                confidence=rec.confidence,
                score=round(rec.score, 4),
                components=ScoreComponents(
                    bpm=round(rec.components.bpm, 4),
                    harmonic=round(rec.components.harmonic, 4),
                    energy=round(rec.components.energy, 4),
                    genre=round(rec.components.genre, 4),
                ),
                reasons=rec.reasons,
            )
        steps.append(
            SetStepOut(
                position=i + 1,
                track=TrackOut.model_validate(track),
                target_energy=step.target_energy,
                transition=transition,
            )
        )

    return SetPlanResponse(
        curve=result.plan.curve,
        requested_minutes=result.requested_minutes,
        estimated_minutes=result.estimated_minutes,
        track_count=len(steps),
        score=result.plan.score,
        steps=steps,
    )
