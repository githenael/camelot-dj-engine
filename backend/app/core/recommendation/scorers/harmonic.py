"""Harmonic (Camelot wheel) compatibility scorer (pure)."""
from __future__ import annotations

from app.core.music_theory import parse_camelot
from app.core.recommendation.params import ScoringParams
from app.core.recommendation.scorers.common import circular_distance

_DEFAULT = ScoringParams()


def score_harmonic(
    seed: str | None, cand: str | None, params: ScoringParams = _DEFAULT
) -> tuple[float, str]:
    a = parse_camelot(seed)
    b = parse_camelot(cand)
    if a is None or b is None:
        return params.neutral, "Key unknown for one track; harmonic match is neutral."

    n1, l1 = a
    n2, l2 = b
    diff = circular_distance(n1, n2)  # 0..6 on the 12-step wheel
    same_mode = l1 == l2

    if seed == cand:
        return 1.0, f"Identical key ({seed}) — perfect harmonic blend."
    if same_mode and diff == 1:
        return 0.90, f"{seed} → {cand} is an adjacent move on the Camelot wheel."
    if diff == 0 and not same_mode:
        return 0.85, f"{seed} → {cand} is a relative major/minor switch."
    if same_mode and diff == 2:
        # The classic "+2" energy-boost two-step.
        return 0.60, f"{seed} → {cand} is an energy-boost two-step move."
    if not same_mode and diff == 1:
        return 0.50, f"{seed} → {cand} is a diagonal move — usable transition."
    return 0.15, f"{seed} → {cand} is not harmonically compatible."
