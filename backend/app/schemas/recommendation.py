"""Recommendation request/response DTOs."""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.recommendation import Intent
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


class MixStateRequest(BaseModel):
    """A live mix snapshot to recommend the next track for (1-4 active decks)."""

    active_track_ids: list[int] = Field(min_length=1, max_length=4)
    intent: Intent | None = None
    limit: int = Field(default=5, ge=1, le=20)
    target_bpm: float | None = Field(default=None, gt=0)
    target_camelot: str | None = None
    target_energy: int | None = Field(default=None, ge=1, le=10)


class MixAnchor(BaseModel):
    """The synthesized seed the scorers ran against."""

    bpm: float | None = None
    camelot: str | None = None
    energy: int | None = None
    genre: str | None = None


class MixRecommendationResponse(BaseModel):
    active_tracks: list[TrackOut]
    anchor: MixAnchor
    intent: Intent | None = None
    recommendations: list[RecommendationItem]
