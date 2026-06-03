"""MixState: the live state of a mix and the recommendation entry point for it.

The product's core abstraction is ``MixState -> Recommendation``. A single
"now playing" track is just the degenerate case of a ``MixState`` with one
active track, so the same engine serves 1-4 active decks, user intent, and
(later) set progression.

The engine derives a synthetic *anchor* ``TrackFeatures`` from the active decks
and reuses the existing per-signal scorers, so there is no second scoring code
path to maintain.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.core.recommendation.engine import recommend
from app.core.recommendation.features import Recommendation, TrackFeatures
from app.core.recommendation.intent import Intent
from app.core.recommendation.params import ScoringParams
from app.core.recommendation.weights import Weights

MAX_ACTIVE_DECKS = 4


@dataclass(frozen=True)
class ActiveTrack:
    """A track currently engaged on a deck."""

    features: TrackFeatures
    deck: int = 1


@dataclass(frozen=True)
class MixState:
    """A snapshot of what is happening in the mix right now.

    Up to four decks may be active. Optional ``target_*`` fields let a caller
    steer the recommendation (e.g. mix toward a higher BPM/energy) regardless of
    what is currently playing.
    """

    active_tracks: list[ActiveTrack] = field(default_factory=list)
    intent: Intent | None = None
    time_in_set_seconds: int | None = None
    target_bpm: float | None = None
    target_camelot: str | None = None
    target_energy: int | None = None

    @property
    def primary(self) -> ActiveTrack | None:
        """The deck we transition *from* — the highest deck number.

        Key and genre come from this deck because they cannot be averaged
        meaningfully across decks.
        """
        if not self.active_tracks:
            return None
        return max(self.active_tracks, key=lambda a: a.deck)

    def active_ids(self) -> set[int]:
        return {a.features.id for a in self.active_tracks}

    def _has_target(self) -> bool:
        return (
            self.target_bpm is not None
            or self.target_camelot is not None
            or self.target_energy is not None
        )

    def anchor(self) -> TrackFeatures:
        """Synthesize the seed the scorers run against.

        BPM and energy are averaged across active decks (each overridable by a
        target); key and genre come from the primary deck (or a target).
        """
        primary = self.primary
        if primary is None and not self._has_target():
            raise ValueError("MixState needs at least one active track or a target value.")

        bpms = [a.features.bpm for a in self.active_tracks if a.features.bpm is not None]
        energies = [
            a.features.energy for a in self.active_tracks if a.features.energy is not None
        ]

        if self.target_bpm is not None:
            bpm: float | None = self.target_bpm
        elif bpms:
            bpm = sum(bpms) / len(bpms)
        else:
            bpm = primary.features.bpm if primary else None

        if self.target_energy is not None:
            energy: int | None = self.target_energy
        elif energies:
            energy = round(sum(energies) / len(energies))
        else:
            energy = primary.features.energy if primary else None

        if self.target_camelot is not None:
            camelot: str | None = self.target_camelot
        else:
            camelot = primary.features.camelot if primary else None

        genre = primary.features.genre if primary else None

        return TrackFeatures(
            id=-1,
            title="MixState anchor",
            artist=None,
            bpm=bpm,
            camelot=camelot,
            energy=energy,
            genre=genre,
        )


def recommend_for_mix(
    mix: MixState,
    candidates: list[TrackFeatures],
    *,
    limit: int = 5,
    weights: Weights | None = None,
    params: ScoringParams | None = None,
) -> list[Recommendation]:
    """Rank candidates as the next track for the given mix state.

    Active-deck tracks are excluded from the pool. Scoring reuses the single-seed
    engine against the derived anchor, honoring the mix's intent.
    """
    anchor = mix.anchor()
    active = mix.active_ids()
    pool = [c for c in candidates if c.id not in active]
    return recommend(
        anchor,
        pool,
        limit=limit,
        weights=weights,
        params=params,
        intent=mix.intent,
    )
