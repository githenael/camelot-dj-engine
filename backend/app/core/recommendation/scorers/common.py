"""Small shared helpers for the pure scorers."""
from __future__ import annotations


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def circular_distance(a: int, b: int, size: int = 12) -> int:
    """Shortest distance between two positions on a circular wheel."""
    d = abs(a - b) % size
    return min(d, size - d)
