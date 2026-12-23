"""Scoring engine: combine the pure scorers into ranked recommendations."""
from __future__ import annotations

import heapq

from app.core.recommendation.features import (
    Recommendation,
    ScoreBreakdown,
    TrackFeatures,
)
from app.core.recommendation.intent import Intent, resolve_intent
from app.core.recommendation.params import ScoringParams
from app.core.recommendation.scorers import (
    score_bpm,
    score_energy,
    score_genre,
    score_harmonic,
)
from app.core.recommendation.weights import Weights


def score_candidate(
    seed: TrackFeatures,
    cand: TrackFeatures,
    weights: Weights,
    params: ScoringParams | None = None,
) -> Recommendation:
    params = params or ScoringParams()
    w = weights.normalized()

    bpm_s, bpm_r = score_bpm(seed.bpm, cand.bpm, params)
    har_s, har_r = score_harmonic(seed.camelot, cand.camelot, params)
    ene_s, ene_r = score_energy(seed.energy, cand.energy, params)
    gen_s, gen_r = score_genre(seed.genre, cand.genre, params)

    total = w.bpm * bpm_s + w.harmonic * har_s + w.energy * ene_s + w.genre * gen_s
    breakdown = ScoreBreakdown(bpm=bpm_s, harmonic=har_s, energy=ene_s, genre=gen_s)

    # Order reasons by each component's contribution so the top reason is the
    # strongest driver of the score.
    reason_pairs = [
        (w.harmonic * har_s, har_r),
        (w.bpm * bpm_s, bpm_r),
        (w.energy * ene_s, ene_r),
        (w.genre * gen_s, gen_r),
    ]
    reasons = [r for _, r in sorted(reason_pairs, key=lambda p: p[0], reverse=True)]

    return Recommendation(
        track=cand,
        confidence=round(total * 100),
        score=total,
        components=breakdown,
        reasons=reasons,
    )


def recommend(
    seed: TrackFeatures,
    candidates: list[TrackFeatures],
    *,
    limit: int = 5,
    weights: Weights | None = None,
    params: ScoringParams | None = None,
    intent: Intent | None = None,
) -> list[Recommendation]:
    """Return the top ``limit`` transition candidates, best first.

    Resolution order: an explicit ``weights``/``params`` always wins; otherwise
    the values come from the ``intent`` profile; otherwise engine defaults.
    """
    intent_weights, intent_params = resolve_intent(intent)
    weights = weights or intent_weights
    params = params or intent_params

    scored = (
        score_candidate(seed, c, weights, params)
        for c in candidates
        if c.id != seed.id
    )
    # Deterministic tie-break: higher score, then higher confidence, then id.
    # A size-k heap keeps the best ``limit`` in O(n log k) instead of sorting
    # all n scores (O(n log n)) just to throw most of them away.
    return heapq.nlargest(
        limit, scored, key=lambda r: (r.score, r.confidence, -r.track.id)
    )
