"""Set planning: build a full DJ set as a journey of transitions.

Pure domain logic (no DB, no FastAPI). Builds on the recommendation engine:
a set is a sequence of tracks where each consecutive pair is a good transition
and each track sits near the desired energy for its slot in the set.
"""
from app.core.planning.energy_curve import EnergyCurve, energy_targets
from app.core.planning.planner import SetPlan, SetStep, plan_set

__all__ = [
    "EnergyCurve",
    "energy_targets",
    "SetPlan",
    "SetStep",
    "plan_set",
]
