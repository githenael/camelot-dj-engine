"""Live deck-awareness endpoints: start/stop a sync session and read deck state."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.live import (
    LiveDeckOut,
    LiveStateResponse,
    ReportedDeck,
    StartLiveRequest,
)
from app.schemas.track import TrackOut
from app.services.live.session_service import (
    LibraryNotFoundError,
    LiveSessionService,
    LiveState,
    NoTracksError,
    UnknownSourceError,
)

router = APIRouter(prefix="/live", tags=["live"])


def _to_response(state: LiveState) -> LiveStateResponse:
    if not state.active or state.decks is None:
        return LiveStateResponse(active=False)
    decks: list[LiveDeckOut] = []
    for d in state.decks:
        decks.append(
            LiveDeckOut(
                deck=d.signal.deck,
                playing=d.signal.playing,
                matched=d.track is not None,
                started_at=d.signal.started_at,
                reported=ReportedDeck(
                    deck=d.signal.deck,
                    title=d.signal.title,
                    artist=d.signal.artist,
                    bpm=d.signal.bpm,
                    key=d.signal.key,
                    playing=d.signal.playing,
                ),
                track=TrackOut.model_validate(d.track) if d.track else None,
            )
        )
    return LiveStateResponse(
        active=True,
        source=state.source_label,
        source_kind=state.source_kind,
        library_id=state.library_id,
        decks=decks,
    )


@router.post("/start", response_model=LiveStateResponse)
def start_live(body: StartLiveRequest, db: Session = Depends(get_db)) -> LiveStateResponse:
    service = LiveSessionService(db)
    try:
        service.start(
            source_kind=body.source,
            library_id=body.library_id,
            interval_seconds=body.interval_seconds,
            start_track_id=body.start_track_id,
            file_path=body.file_path,
        )
    except LibraryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoTracksError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UnknownSourceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _to_response(service.state())


@router.post("/stop", response_model=LiveStateResponse)
def stop_live(db: Session = Depends(get_db)) -> LiveStateResponse:
    service = LiveSessionService(db)
    service.stop()
    return _to_response(service.state())


@router.get("/state", response_model=LiveStateResponse)
def live_state(db: Session = Depends(get_db)) -> LiveStateResponse:
    service = LiveSessionService(db)
    return _to_response(service.state())
