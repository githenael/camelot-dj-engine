"""Pure recommendation engine.

Scores transition candidates against a seed track using four signals:
BPM, harmonic (Camelot), energy progression, and genre. Everything here is a
pure function over dataclasses — no DB, no FastAPI — so it is fully unit-testable
and deterministic.

See ``docs/recommendation-algorithm.md`` for the model description.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from app.core.music_theory import parse_camelot

# ---------------------------------------------------------------------------
# Domain data structures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TrackFeatures:
    """The minimal view of a track the engine needs to score it."""

    id: int
    title: str
    artist: str | None = None
    bpm: float | None = None
    camelot: str | None = None
    energy: int | None = None
    genre: str | None = None


@dataclass(frozen=True)
class Weights:
    bpm: float = 0.30
    harmonic: float = 0.35
    energy: float = 0.20
    genre: float = 0.15

    def normalized(self) -> "Weights":
        total = self.bpm + self.harmonic + self.energy + self.genre
        if total <= 0:
            return Weights()
        return Weights(
            bpm=self.bpm / total,
            harmonic=self.harmonic / total,
            energy=self.energy / total,
            genre=self.genre / total,
        )


@dataclass(frozen=True)
class ScoreBreakdown:
    bpm: float
    harmonic: float
    energy: float
    genre: float


@dataclass
class Recommendation:
    track: TrackFeatures
    confidence: int  # 0..100
    score: float  # 0..1
    components: ScoreBreakdown
    reasons: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Tuning constants (documented in docs/recommendation-algorithm.md)
# ---------------------------------------------------------------------------

_BPM_TOLERANCE = 0.06  # ~6% tempo window before score decays meaningfully
_HALF_DOUBLE_DISCOUNT = 0.9
_IDEAL_ENERGY_STEP = 1
_ENERGY_SPREAD = 2.0
_NEUTRAL = 0.5  # used when a signal is unknown

# Genre families: members of the same set are considered closely related.
_GENRE_FAMILIES: list[set[str]] = [
    {"house", "tech house", "deep house", "progressive house", "afro house", "melodic house"},
    {"techno", "tech house", "minimal", "melodic techno"},
    {"trance", "progressive trance", "psytrance", "uplifting trance"},
    {"drum and bass", "dnb", "jungle", "liquid dnb"},
    {"dubstep", "bass", "riddim", "future bass"},
    {"hip hop", "hip-hop", "rap", "trap", "r&b", "rnb"},
    {"disco", "nu disco", "funk", "soul"},
    {"pop", "dance pop", "electropop"},
]


# ---------------------------------------------------------------------------
# Component scorers
# ---------------------------------------------------------------------------


def score_bpm(seed: float | None, cand: float | None) -> tuple[float, str]:
    if not seed or not cand:
        return _NEUTRAL, "BPM unknown for one track; treated as neutral."

    ratio = cand / seed
    # Consider same-tempo and half/double-time alignments.
    candidates = [
        (abs(ratio - 1.0), 1.0),
        (abs(ratio * 2 - 1.0), _HALF_DOUBLE_DISCOUNT),  # cand is ~half of seed
        (abs(ratio / 2 - 1.0), _HALF_DOUBLE_DISCOUNT),  # cand is ~double of seed
    ]
    pct, discount = min(candidates, key=lambda c: c[0])
    # Gaussian falloff: small tempo differences are nearly free, large ones decay
    # quickly. At pct == TOLERANCE the score is ~0.61.
    score = math.exp(-0.5 * (pct / _BPM_TOLERANCE) ** 2) * discount

    if discount < 1.0 and score > 0.5:
        reason = f"Half/double-time match works ({cand:g} vs {seed:g} BPM)."
    elif pct <= 0.02:
        reason = f"Tempo is a near-perfect match ({cand:g} vs {seed:g} BPM)."
    elif pct <= 0.06:
        reason = f"Tempo is close and beatmatchable ({cand:g} vs {seed:g} BPM)."
    else:
        reason = f"Tempo gap is wide ({cand:g} vs {seed:g} BPM)."
    return _clamp(score), reason


def score_harmonic(seed: str | None, cand: str | None) -> tuple[float, str]:
    a = parse_camelot(seed)
    b = parse_camelot(cand)
    if a is None or b is None:
        return _NEUTRAL, "Key unknown for one track; harmonic match is neutral."

    n1, l1 = a
    n2, l2 = b
    diff = _circular_distance(n1, n2)  # 0..6 on the 12-step wheel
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


def score_energy(seed: int | None, cand: int | None) -> tuple[float, str]:
    if seed is None or cand is None:
        return _NEUTRAL, "Energy unknown for one track; treated as neutral."
    delta = cand - seed
    score = math.exp(-((delta - _IDEAL_ENERGY_STEP) ** 2) / (2 * _ENERGY_SPREAD**2))
    if delta == 0:
        reason = f"Energy holds steady (level {seed})."
    elif 0 < delta <= 2:
        reason = f"Energy steps up ({seed} → {cand}), building the set."
    elif delta > 2:
        reason = f"Energy jumps sharply ({seed} → {cand})."
    else:
        reason = f"Energy drops ({seed} → {cand})."
    return _clamp(score), reason


def score_genre(seed: str | None, cand: str | None) -> tuple[float, str]:
    if not seed or not cand:
        return 0.3, "Genre unknown for one track."
    s, c = seed.strip().lower(), cand.strip().lower()
    if s == c:
        return 1.0, f"Same genre ({seed})."
    for family in _GENRE_FAMILIES:
        if s in family and c in family:
            return 0.7, f"Closely related genres ({seed} ↔ {cand})."
    jac = _jaccard(_tokens(s), _tokens(c))
    if jac > 0:
        return _clamp(jac * 0.6), f"Partial genre overlap ({seed} ↔ {cand})."
    return 0.3, f"Different genres ({seed} vs {cand})."


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def score_candidate(
    seed: TrackFeatures, cand: TrackFeatures, weights: Weights
) -> Recommendation:
    w = weights.normalized()
    bpm_s, bpm_r = score_bpm(seed.bpm, cand.bpm)
    har_s, har_r = score_harmonic(seed.camelot, cand.camelot)
    ene_s, ene_r = score_energy(seed.energy, cand.energy)
    gen_s, gen_r = score_genre(seed.genre, cand.genre)

    total = w.bpm * bpm_s + w.harmonic * har_s + w.energy * ene_s + w.genre * gen_s
    breakdown = ScoreBreakdown(bpm=bpm_s, harmonic=har_s, energy=ene_s, genre=gen_s)

    # Order reasons by the component's contribution so the top reason is the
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
) -> list[Recommendation]:
    """Return the top ``limit`` transition candidates, best first."""
    weights = weights or Weights()
    scored = [
        score_candidate(seed, c, weights)
        for c in candidates
        if c.id != seed.id
    ]
    # Deterministic tie-break: higher score, then higher confidence, then id.
    scored.sort(key=lambda r: (r.score, r.confidence, -r.track.id), reverse=True)
    return scored[:limit]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _circular_distance(a: int, b: int, size: int = 12) -> int:
    d = abs(a - b) % size
    return min(d, size - d)


def _tokens(s: str) -> set[str]:
    return {t for t in re.split(r"[\s/&,-]+", s) if t}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0
