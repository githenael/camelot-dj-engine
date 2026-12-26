"""Recommendation endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_workspace_db
from app.core import recommendation as engine
from app.models.track import Track
from app.schemas.recommendation import (
    MixAnchor,
    MixRecommendationResponse,
    MixStateRequest,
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


def _to_items(
    paired: list[tuple[Track, engine.Recommendation]],
) -> list[RecommendationItem]:
    return [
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
    db: Session = Depends(get_workspace_db),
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

    return RecommendationResponse(
        seed=TrackOut.model_validate(seed),
        recommendations=_to_items(paired),
    )


@router.post("/mix", response_model=MixRecommendationResponse)
def recommend_for_mix_state(
    body: MixStateRequest,
    db: Session = Depends(get_workspace_db),
) -> MixRecommendationResponse:
    """Recommend the next track for a live mix (1-4 active decks + intent)."""
    service = RecommendationService(db)
    try:
        mix, active, paired = service.recommend_for_mixstate(
            body.active_track_ids,
            intent=body.intent,
            limit=body.limit,
            target_bpm=body.target_bpm,
            target_camelot=body.target_camelot,
            target_energy=body.target_energy,
        )
    except TrackNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    anchor = mix.anchor()
    return MixRecommendationResponse(
        active_tracks=[TrackOut.model_validate(t) for t in active],
        anchor=MixAnchor(
            bpm=round(anchor.bpm, 2) if anchor.bpm is not None else None,
            camelot=anchor.camelot,
            energy=anchor.energy,
            genre=anchor.genre,
        ),
        intent=body.intent,
        recommendations=_to_items(paired),
    )
