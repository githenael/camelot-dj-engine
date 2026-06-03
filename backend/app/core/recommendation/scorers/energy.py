"""Energy-progression scorer (pure).

A Gaussian centered on ``params.ideal_energy_step`` rewards moving energy in the
intended direction. The default ideal step is +1 (sets should gently build);
intent profiles shift it (e.g. cool-down uses a negative step).
"""
from __future__ import annotations

import math

from app.core.recommendation.params import ScoringParams
from app.core.recommendation.scorers.common import clamp

_DEFAULT = ScoringParams()


def score_energy(
    seed: int | None, cand: int | None, params: ScoringParams = _DEFAULT
) -> tuple[float, str]:
    if seed is None or cand is None:
        return params.neutral, "Energy unknown for one track; treated as neutral."
    delta = cand - seed
    score = math.exp(
        -((delta - params.ideal_energy_step) ** 2) / (2 * params.energy_spread**2)
    )
    if delta == 0:
        reason = f"Energy holds steady (level {seed})."
    elif 0 < delta <= 2:
        reason = f"Energy steps up ({seed} → {cand}), building the set."
    elif delta > 2:
        reason = f"Energy jumps sharply ({seed} → {cand})."
    else:
        reason = f"Energy drops ({seed} → {cand}), cooling down."
    return clamp(score), reason
