"""Tunable scoring parameters.

Pulling these out of the scorers keeps the magic numbers configurable and lets
user-intent profiles (see ``intent.py``) reshape the curves without touching the
scoring math.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScoringParams:
    # BPM
    bpm_tolerance: float = 0.06  # ~6% tempo window before score decays meaningfully
    half_double_discount: float = 0.9

    # Energy progression
    ideal_energy_step: float = 1.0  # target delta in energy level (seed -> candidate)
    energy_spread: float = 2.0

    # Genre
    reward_genre_change: bool = False  # when True, different genres score higher

    # Shared
    neutral: float = 0.5  # used when a signal is unknown
