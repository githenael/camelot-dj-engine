"""Recommendation endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core import recommendation as engine
from app.schemas.recommendation import (
    RecommendationItem,
    RecommendationResponse,
    ScoreComponents,
)
from app.schemas.track import TrackOut
from app.services.recommendation_service import (
    RecommendationService,
    TrackNotFoundError,
)

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("/{track_id}", response_model=RecommendationResponse)
def get_recommendations(
    track_id: int,
    limit: int = Query(default=5, ge=1, le=20),
    intent: engine.Intent | None = Query(
        default=None,
        description="Mixing intent: build_energy|maintain_vibe|switch_genres|cool_down",
    ),
    w_bpm: float | None = Query(default=None, ge=0),
    w_harmonic: float | None = Query(default=None, ge=0),
    w_energy: float | None = Query(default=None, ge=0),
    w_genre: float | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    weights = None
    overrides = [w_bpm, w_harmonic, w_energy, w_genre]
    if any(w is not None for w in overrides):
        defaults = engine.Weights()
        weights = engine.Weights(
            bpm=w_bpm if w_bpm is not None else defaults.bpm,
            harmonic=w_harmonic if w_harmonic is not None else defaults.harmonic,
            energy=w_energy if w_energy is not None else defaults.energy,
            genre=w_genre if w_genre is not None else defaults.genre,
        )

    service = RecommendationService(db)
    try:
        seed, paired = service.recommend_next(
            track_id, limit=limit, weights=weights, intent=intent
        )
    except TrackNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    items = [
        RecommendationItem(
            track=TrackOut.model_validate(track),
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
        for track, rec in paired
    ]
    return RecommendationResponse(seed=TrackOut.model_validate(seed), recommendations=items)
