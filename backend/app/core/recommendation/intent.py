"""User-intent profiles.

An intent reshapes the default weights and scoring params to match what the DJ
is trying to do with the next transition. Profiles are pure data so they are
trivially testable and easy to tune.
"""
from __future__ import annotations

from enum import StrEnum

from app.core.recommendation.params import ScoringParams
from app.core.recommendation.weights import Weights


class Intent(StrEnum):
    BUILD_ENERGY = "build_energy"
    MAINTAIN_VIBE = "maintain_vibe"
    SWITCH_GENRES = "switch_genres"
    COOL_DOWN = "cool_down"


# Each profile: (weights, params). Weights are normalized by the engine.
_PROFILES: dict[Intent, tuple[Weights, ScoringParams]] = {
    Intent.BUILD_ENERGY: (
        Weights(bpm=0.25, harmonic=0.30, energy=0.35, genre=0.10),
        ScoringParams(ideal_energy_step=2.5, energy_spread=2.0),
    ),
    Intent.MAINTAIN_VIBE: (
        Weights(bpm=0.30, harmonic=0.38, energy=0.12, genre=0.20),
        ScoringParams(ideal_energy_step=0.0, energy_spread=1.5),
    ),
    Intent.SWITCH_GENRES: (
        Weights(bpm=0.30, harmonic=0.30, energy=0.10, genre=0.30),
        ScoringParams(reward_genre_change=True),
    ),
    Intent.COOL_DOWN: (
        Weights(bpm=0.28, harmonic=0.32, energy=0.30, genre=0.10),
        ScoringParams(ideal_energy_step=-2.0, energy_spread=2.0),
    ),
}


def resolve_intent(intent: Intent | None) -> tuple[Weights, ScoringParams]:
    """Return the (weights, params) for an intent, or the engine defaults."""
    if intent is None:
        return Weights(), ScoringParams()
    return _PROFILES[intent]
