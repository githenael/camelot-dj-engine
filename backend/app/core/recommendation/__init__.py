"""Pure recommendation engine (no DB, no FastAPI).

Public API is re-exported here so callers can keep using
``from app.core import recommendation as engine``.

See ``docs/recommendation-algorithm.md`` for the model description.
"""
from app.core.recommendation.engine import recommend, score_candidate
from app.core.recommendation.features import (
    Recommendation,
    ScoreBreakdown,
    TrackFeatures,
)
from app.core.recommendation.index import CandidateIndex, QueryStats
from app.core.recommendation.intent import Intent, resolve_intent
from app.core.recommendation.mixstate import (
    ActiveTrack,
    MixState,
    recommend_for_mix,
)
from app.core.recommendation.params import ScoringParams
from app.core.recommendation.scorers import (
    score_bpm,
    score_energy,
    score_genre,
    score_harmonic,
)
from app.core.recommendation.weights import Weights

__all__ = [
    "CandidateIndex",
    "QueryStats",
    "TrackFeatures",
    "ScoreBreakdown",
    "Recommendation",
    "Weights",
    "ScoringParams",
    "Intent",
    "resolve_intent",
    "MixState",
    "ActiveTrack",
    "recommend_for_mix",
    "recommend",
    "score_candidate",
    "score_bpm",
    "score_harmonic",
    "score_energy",
    "score_genre",
]
