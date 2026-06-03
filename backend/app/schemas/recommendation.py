"""Recommendation request/response DTOs."""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.track import TrackOut


class ScoreComponents(BaseModel):
    bpm: float = Field(ge=0, le=1)
    harmonic: float = Field(ge=0, le=1)
    energy: float = Field(ge=0, le=1)
    genre: float = Field(ge=0, le=1)


class RecommendationItem(BaseModel):
    track: TrackOut
    confidence: int = Field(ge=0, le=100)
    score: float = Field(ge=0, le=1)
    components: ScoreComponents
    reasons: list[str]


class RecommendationResponse(BaseModel):
    seed: TrackOut
    recommendations: list[RecommendationItem]
