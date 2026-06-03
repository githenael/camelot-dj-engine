"""Configurable component weights for the weighted-sum score."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Weights:
    bpm: float = 0.30
    harmonic: float = 0.35
    energy: float = 0.20
    genre: float = 0.15

    def normalized(self) -> Weights:
        total = self.bpm + self.harmonic + self.energy + self.genre
        if total <= 0:
            return Weights()
        return Weights(
            bpm=self.bpm / total,
            harmonic=self.harmonic / total,
            energy=self.energy / total,
            genre=self.genre / total,
        )
