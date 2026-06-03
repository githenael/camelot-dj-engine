"""BPM compatibility scorer (pure)."""
from __future__ import annotations

import math

from app.core.recommendation.params import ScoringParams
from app.core.recommendation.scorers.common import clamp

_DEFAULT = ScoringParams()


def score_bpm(
    seed: float | None, cand: float | None, params: ScoringParams = _DEFAULT
) -> tuple[float, str]:
    if not seed or not cand:
        return params.neutral, "BPM unknown for one track; treated as neutral."

    ratio = cand / seed
    # Consider same-tempo and half/double-time alignments.
    candidates = [
        (abs(ratio - 1.0), 1.0),
        (abs(ratio * 2 - 1.0), params.half_double_discount),  # cand ~half of seed
        (abs(ratio / 2 - 1.0), params.half_double_discount),  # cand ~double of seed
    ]
    pct, discount = min(candidates, key=lambda c: c[0])
    # Gaussian falloff: small tempo differences are nearly free, large ones decay
    # quickly. At pct == tolerance the score is ~0.61.
    score = math.exp(-0.5 * (pct / params.bpm_tolerance) ** 2) * discount

    if discount < 1.0 and score > 0.5:
        reason = f"Half/double-time match works ({cand:g} vs {seed:g} BPM)."
    elif pct <= 0.02:
        reason = f"Tempo is a near-perfect match ({cand:g} vs {seed:g} BPM)."
    elif pct <= 0.06:
        reason = f"Tempo is close and beatmatchable ({cand:g} vs {seed:g} BPM)."
    else:
        reason = f"Tempo gap is wide ({cand:g} vs {seed:g} BPM)."
    return clamp(score), reason
