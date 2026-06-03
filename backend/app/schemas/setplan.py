"""Set-planning request/response DTOs."""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.planning import EnergyCurve
from app.schemas.recommendation import ScoreComponents
from app.schemas.track import TrackOut


class SetPlanRequest(BaseModel):
    library_id: int
    start_track_id: int | None = None
    start_genre: str | None = None
    end_genre: str | None = None
    genre: str | None = None  # optional name filter (substring, case-insensitive)
    min_bpm: float | None = Field(default=None, ge=0, le=400)
    max_bpm: float | None = Field(default=None, ge=0, le=400)
    duration_minutes: int = Field(default=60, ge=5, le=600)
    curve: EnergyCurve = EnergyCurve.BUILD


class TransitionOut(BaseModel):
    confidence: int = Field(ge=0, le=100)
    score: float = Field(ge=0, le=1)
    components: ScoreComponents
    reasons: list[str]


class SetStepOut(BaseModel):
    position: int
    track: TrackOut
    target_energy: float
    transition: TransitionOut | None  # None for the opener


class SetPlanResponse(BaseModel):
    curve: EnergyCurve
    requested_minutes: int
    estimated_minutes: float
    track_count: int
    score: float
    steps: list[SetStepOut]
