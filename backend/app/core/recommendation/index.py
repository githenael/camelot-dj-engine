"""Candidate index: exact top-k retrieval without scoring the whole library.

The naive way to recommend the next track is to score every track in the
library and sort. That is O(n log n) per request and, before this module, the
service also capped the pool at the first 500 tracks in import order, so in a
large library the best transition could be skipped entirely.

This index keeps the same answer as a full scan (it is *exact*, not a
heuristic) while scoring only a small slice of the library:

1. **Bucket by Camelot key, sort by BPM.** Tracks are grouped into one bucket
   per Camelot code (24 + one for unknown keys). Inside a bucket the tracks are
   kept sorted by BPM, so any tempo window is two binary searches away.

2. **Cells with an upper bound.** For a seed track, every (key bucket, BPM band)
   pair is a *cell*. Every track in a cell shares the same harmonic score (it
   depends only on the key relation), and its BPM score can be at most the
   score at the near edge of the band. Energy and genre are bounded by 1. So
   each cell has a cheap upper bound on the total score of anything inside it.

3. **Branch and bound.** Visit cells from the highest bound down, scoring their
   tracks into a size-k min-heap. Stop as soon as the heap is full and its
   worst score is strictly greater than the next cell's bound: nothing left can
   beat what we have, so the result equals a full scan's.

Building the index is O(n log n) once per library version; a query costs about
O(cells * log n) for the binary searches plus the tracks actually scored.
"""
from __future__ import annotations

import heapq
import itertools
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass

from app.core.music_theory import parse_camelot
from app.core.recommendation.engine import score_candidate
from app.core.recommendation.features import Recommendation, TrackFeatures
from app.core.recommendation.intent import Intent, resolve_intent
from app.core.recommendation.params import ScoringParams
from app.core.recommendation.scorers import score_bpm, score_harmonic
from app.core.recommendation.weights import Weights

# Edges of the tempo-distance bands, as a fraction of the anchor BPM. The last
# band is open-ended (everything further away). Finer bands mean tighter
# bounds (earlier stopping) at the cost of a few more binary searches.
BAND_EDGES: tuple[float, ...] = (0.0, 0.02, 0.04, 0.06, 0.09, 0.13)

_EPS = 1e-9  # widen interval edges slightly so float noise can't drop a track

# Energy and genre scores never exceed 1.0, so 1.0 is a safe bound for both.
_MAX_ENERGY = 1.0
_MAX_GENRE = 1.0


@dataclass
class _Bucket:
    """All tracks sharing one Camelot key: known BPMs sorted, unknowns apart."""

    bpms: list[float]
    tracks: list[TrackFeatures]  # parallel to ``bpms``
    unknown_bpm: list[TrackFeatures]


@dataclass(frozen=True)
class QueryStats:
    library_size: int
    scored: int
    cells_visited: int
    cells_total: int


@dataclass(frozen=True)
class _Cell:
    bound: float
    key: str | None
    band: int  # index into BAND_EDGES; -1 = unknown-BPM tracks; -2 = whole bucket


def _known_bpm(bpm: float | None) -> bool:
    return bool(bpm) and bpm > 0  # score_bpm treats 0/None as unknown


def _rank_key(rec: Recommendation) -> tuple[float, int, int]:
    """Same ordering as ``engine.recommend``: score, then confidence, then lower id."""
    return (rec.score, rec.confidence, -rec.track.id)


class CandidateIndex:
    """Immutable index over one library's tracks."""

    def __init__(self, tracks: Iterable[TrackFeatures]):
        grouped: dict[str | None, list[TrackFeatures]] = {}
        for t in tracks:
            key = t.camelot if parse_camelot(t.camelot) is not None else None
            grouped.setdefault(key, []).append(t)

        self._buckets: dict[str | None, _Bucket] = {}
        self._size = 0
        for key, items in grouped.items():
            known = sorted(
                (t for t in items if _known_bpm(t.bpm)),
                key=lambda t: (float(t.bpm), t.id),  # type: ignore[arg-type]
            )
            unknown = [t for t in items if not _known_bpm(t.bpm)]
            self._buckets[key] = _Bucket(
                bpms=[float(t.bpm) for t in known],  # type: ignore[arg-type]
                tracks=known,
                unknown_bpm=unknown,
            )
            self._size += len(items)

    def __len__(self) -> int:
        return self._size

    def all_tracks(self) -> list[TrackFeatures]:
        out: list[TrackFeatures] = []
        for b in self._buckets.values():
            out.extend(b.tracks)
            out.extend(b.unknown_bpm)
        return out

    # ----- query ------------------------------------------------------------
    def top_k(
        self,
        seed: TrackFeatures,
        k: int = 5,
        *,
        weights: Weights | None = None,
        params: ScoringParams | None = None,
        intent: Intent | None = None,
        exclude: Iterable[int] = (),
        allow: Callable[[TrackFeatures], bool] | None = None,
    ) -> tuple[list[Recommendation], QueryStats]:
        """Best ``k`` transitions from ``seed``; identical to ``engine.recommend``."""
        intent_weights, intent_params = resolve_intent(intent)
        weights = weights or intent_weights
        params = params or intent_params
        w = weights.normalized()
        excluded = set(exclude) | {seed.id}

        cells = sorted(
            self._cells(seed, w, params), key=lambda c: c.bound, reverse=True
        )
        heap: list[tuple[tuple[float, int, int], int, Recommendation]] = []
        tie = itertools.count()  # keeps heap entries comparable
        seen: set[int] = set()
        scored = visited = 0

        for cell in cells:
            if k <= 0:
                break
            if len(heap) == k and heap[0][0][0] > cell.bound:
                break  # nothing in this or any later cell can make the top k
            visited += 1
            for cand in self._cell_tracks(seed, cell):
                if cand.id in seen or cand.id in excluded:
                    continue
                seen.add(cand.id)
                if allow is not None and not allow(cand):
                    continue
                rec = score_candidate(seed, cand, weights, params)
                scored += 1
                entry = (_rank_key(rec), next(tie), rec)
                if len(heap) < k:
                    heapq.heappush(heap, entry)
                elif entry[0] > heap[0][0]:
                    heapq.heapreplace(heap, entry)

        results = [e[2] for e in sorted(heap, key=lambda e: e[0], reverse=True)]
        stats = QueryStats(
            library_size=self._size,
            scored=scored,
            cells_visited=visited,
            cells_total=len(cells),
        )
        return results, stats

    # ----- internals --------------------------------------------------------
    def _cells(
        self, seed: TrackFeatures, w: Weights, params: ScoringParams
    ) -> Iterator[_Cell]:
        rest = w.energy * _MAX_ENERGY + w.genre * _MAX_GENRE
        neutral_bpm = w.bpm * params.neutral
        seed_bpm = float(seed.bpm) if _known_bpm(seed.bpm) else None

        for key, bucket in self._buckets.items():
            harmonic, _ = score_harmonic(seed.camelot, key, params)
            base = w.harmonic * harmonic + rest
            if seed_bpm is None:
                # Every track gets the neutral BPM score: one cell per bucket.
                yield _Cell(base + neutral_bpm, key, -2)
                continue
            if bucket.unknown_bpm:
                yield _Cell(base + neutral_bpm, key, -1)
            if not bucket.tracks:
                continue
            for band, lo in enumerate(BAND_EDGES):
                # Best possible BPM score in this band is at its near edge, with
                # no half/double discount (an over-estimate is still a bound).
                bpm_best, _ = score_bpm(seed_bpm, seed_bpm * (1 + lo), params)
                yield _Cell(base + w.bpm * bpm_best, key, band)

    def _cell_tracks(self, seed: TrackFeatures, cell: _Cell) -> Iterator[TrackFeatures]:
        bucket = self._buckets[cell.key]
        if cell.band == -2:
            yield from bucket.tracks
            yield from bucket.unknown_bpm
            return
        if cell.band == -1:
            yield from bucket.unknown_bpm
            return
        if cell.band == len(BAND_EDGES) - 1:
            yield from bucket.tracks  # open-ended far band: whatever is left
            return

        lo, hi = BAND_EDGES[cell.band], BAND_EDGES[cell.band + 1]
        s = float(seed.bpm)  # type: ignore[arg-type]
        bpms = bucket.bpms
        # Same tempo, half time, double time: the scorer takes the closest.
        for anchor in (s, s / 2, s * 2):
            above = (anchor * (1 + lo) - _EPS, anchor * (1 + hi) + _EPS)
            below = (anchor * (1 - hi) - _EPS, anchor * (1 - lo) + _EPS)
            for low, high in (above, below):
                i, j = bisect_left(bpms, low), bisect_right(bpms, high)
                yield from bucket.tracks[i:j]
