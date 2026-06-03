"""Beam-search set planner over the recommendation engine.

Each step's objective blends three things:
- transition quality from the previous track (the existing scorer),
- how close the candidate's energy is to the curve target for that slot,
- (near the end) how well the candidate matches the destination genre.

A small beam keeps the best partial sets so a locally-greedy pick can't paint
the set into a corner.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.core.planning.energy_curve import EnergyCurve, energy_targets
from app.core.recommendation import (
    Recommendation,
    ScoringParams,
    TrackFeatures,
    Weights,
    score_candidate,
)
from app.core.recommendation.scorers.genre import score_genre

# Objective weights (transition vs energy-fit vs genre-goal).
W_TRANSITION = 0.5
W_ENERGY_FIT = 0.3
W_GENRE_GOAL = 0.2
ENERGY_FIT_SPREAD = 2.0


@dataclass
class SetStep:
    track: TrackFeatures
    target_energy: float
    # The transition *into* this track from the previous one (None for the opener).
    transition: Recommendation | None


@dataclass
class SetPlan:
    steps: list[SetStep]
    curve: EnergyCurve
    score: float  # mean step objective across transitions (0..1)


def _energy_fit(energy: int | None, target: float) -> float:
    if energy is None:
        return 0.5
    d = abs(float(energy) - target)
    return math.exp(-0.5 * (d / ENERGY_FIT_SPREAD) ** 2)


def _genre_goal(genre: str | None, end_genre: str | None) -> float:
    if not end_genre:
        return 0.0
    score, _ = score_genre(end_genre, genre, ScoringParams())
    return score


def plan_set(
    start: TrackFeatures,
    candidates: list[TrackFeatures],
    *,
    length: int,
    curve: EnergyCurve = EnergyCurve.BUILD,
    end_genre: str | None = None,
    weights: Weights | None = None,
    params: ScoringParams | None = None,
    beam_width: int = 6,
) -> SetPlan:
    """Plan a set of up to ``length`` tracks starting from ``start``."""
    weights = weights or Weights()
    params = params or ScoringParams()

    pool = [c for c in candidates if c.id != start.id]
    length = max(1, min(length, len(pool) + 1))
    targets = energy_targets(curve, length, start.energy)

    opener = SetStep(track=start, target_energy=targets[0], transition=None)
    # Each beam: (path, used_ids, cumulative_objective)
    beams: list[tuple[list[SetStep], set[int], float]] = [([opener], {start.id}, 0.0)]

    for i in range(1, length):
        target = targets[i]
        progress = i / (length - 1) if length > 1 else 1.0
        next_beams: list[tuple[list[SetStep], set[int], float]] = []

        for path, used, cum in beams:
            prev = path[-1].track
            scored = []
            for cand in pool:
                if cand.id in used:
                    continue
                rec = score_candidate(prev, cand, weights, params)
                fit = _energy_fit(cand.energy, target)
                goal = _genre_goal(cand.genre, end_genre)
                objective = (
                    W_TRANSITION * rec.score
                    + W_ENERGY_FIT * fit
                    + W_GENRE_GOAL * (progress * goal)
                )
                scored.append((objective, cand, rec))

            scored.sort(key=lambda x: (x[0], x[2].score, -x[1].id), reverse=True)
            for objective, cand, rec in scored[:beam_width]:
                step = SetStep(track=cand, target_energy=target, transition=rec)
                next_beams.append((path + [step], used | {cand.id}, cum + objective))

        if not next_beams:
            break
        next_beams.sort(key=lambda b: b[2], reverse=True)
        beams = next_beams[:beam_width]

    best_path, _, best_cum = max(beams, key=lambda b: b[2])
    transitions = max(1, len(best_path) - 1)
    return SetPlan(steps=best_path, curve=curve, score=round(best_cum / transitions, 4))
