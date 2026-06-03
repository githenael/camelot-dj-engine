"""Energy-curve modeling for set planning.

An energy curve maps each slot in a set (0..n-1) to a target energy (1..10).
The planner then prefers tracks whose energy sits near that target, so the set
follows a deliberate arc instead of drifting.
"""
from __future__ import annotations

import math
from enum import StrEnum

ENERGY_MIN = 1.0
ENERGY_MAX = 10.0


class EnergyCurve(StrEnum):
    BUILD = "build"  # rise steadily from the opener to a high finish
    PEAK = "peak"  # rise to a peak ~2/3 through, then come down
    WAVE = "wave"  # oscillate up and down around the start
    COOLDOWN = "cooldown"  # descend from the start toward a chilled finish
    STEADY = "steady"  # hold roughly the start energy throughout


def _clamp(value: float) -> float:
    return max(ENERGY_MIN, min(ENERGY_MAX, value))


def energy_targets(
    curve: EnergyCurve,
    n: int,
    start_energy: float | None = None,
) -> list[float]:
    """Return ``n`` target energies (1..10) describing the desired arc.

    ``start_energy`` anchors the first slot; defaults to a mid value of 5.
    """
    if n <= 0:
        return []
    start = float(start_energy) if start_energy is not None else 5.0
    start = _clamp(start)
    if n == 1:
        return [round(start, 1)]

    out: list[float] = []
    for i in range(n):
        p = i / (n - 1)  # 0..1 progress through the set
        if curve == EnergyCurve.STEADY:
            v = start
        elif curve == EnergyCurve.BUILD:
            v = start + (ENERGY_MAX - start) * p
        elif curve == EnergyCurve.COOLDOWN:
            v = start - (start - ENERGY_MIN) * p
        elif curve == EnergyCurve.PEAK:
            peak_pos = 0.66
            peak = max(start, 9.0)
            if p <= peak_pos:
                v = start + (peak - start) * (p / peak_pos)
            else:
                v = peak - (peak - 5.0) * ((p - peak_pos) / (1 - peak_pos))
        elif curve == EnergyCurve.WAVE:
            v = start + 2.0 * math.sin(2 * math.pi * p)
        else:  # pragma: no cover - exhaustive
            v = start
        out.append(round(_clamp(v), 1))
    return out
