"""Genre-similarity scorer (pure).

By default rewards genre cohesion. When ``params.reward_genre_change`` is set
(the "switch genres" intent) the polarity is flipped: a tasteful jump to a
different genre scores high while staying identical scores low.
"""
from __future__ import annotations

import re

from app.core.recommendation.params import ScoringParams
from app.core.recommendation.scorers.common import clamp

_DEFAULT = ScoringParams()

# Genre families: members of the same set are considered closely related.
GENRE_FAMILIES: list[set[str]] = [
    {"house", "tech house", "deep house", "progressive house", "afro house", "melodic house"},
    {"techno", "tech house", "minimal", "melodic techno"},
    {"trance", "progressive trance", "psytrance", "uplifting trance"},
    {"drum and bass", "dnb", "jungle", "liquid dnb"},
    {"dubstep", "bass", "riddim", "future bass"},
    {"hip hop", "hip-hop", "rap", "trap", "r&b", "rnb"},
    {"disco", "nu disco", "funk", "soul"},
    {"pop", "dance pop", "electropop"},
]


def score_genre(
    seed: str | None, cand: str | None, params: ScoringParams = _DEFAULT
) -> tuple[float, str]:
    if not seed or not cand:
        return 0.3, "Genre unknown for one track."

    s, c = seed.strip().lower(), cand.strip().lower()
    same = s == c
    related = same or _same_family(s, c) or _jaccard(_tokens(s), _tokens(c)) > 0

    if params.reward_genre_change:
        # Intent: deliberately switch genres -> reward difference.
        if same:
            return 0.3, f"Same genre ({seed}) — no genre change."
        if related:
            return 0.7, f"Adjacent genre shift ({seed} → {cand})."
        return 1.0, f"Bold genre switch ({seed} → {cand})."

    if same:
        return 1.0, f"Same genre ({seed})."
    if _same_family(s, c):
        return 0.7, f"Closely related genres ({seed} ↔ {cand})."
    jac = _jaccard(_tokens(s), _tokens(c))
    if jac > 0:
        return clamp(jac * 0.6), f"Partial genre overlap ({seed} ↔ {cand})."
    return 0.3, f"Different genres ({seed} vs {cand})."


def _same_family(s: str, c: str) -> bool:
    return any(s in family and c in family for family in GENRE_FAMILIES)


def _tokens(s: str) -> set[str]:
    return {t for t in re.split(r"[\s/&,-]+", s) if t}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0
