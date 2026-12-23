"""The candidate index must return exactly what a full scan returns.

``engine.recommend`` (score everything, keep the best k) is the reference. The
index prunes with upper bounds, so these tests check it against the reference
across many random libraries, seeds, weights and intents, including tracks with
missing BPM, key, energy or genre.
"""
from __future__ import annotations

import random

import pytest

from app.core.recommendation import (
    CandidateIndex,
    Intent,
    TrackFeatures,
    Weights,
    recommend,
)

KEYS = [f"{n}{m}" for n in range(1, 13) for m in "AB"]
GENRES = ["Afro House", "Amapiano", "House", "Deep House", "Disco", "3-Step", "Tech House"]


def _library(rng: random.Random, n: int) -> list[TrackFeatures]:
    tracks = []
    for i in range(1, n + 1):
        tracks.append(
            TrackFeatures(
                id=i,
                title=f"t{i}",
                bpm=None if rng.random() < 0.05 else round(rng.uniform(60, 175), 2),
                camelot=None if rng.random() < 0.05 else rng.choice(KEYS),
                energy=None if rng.random() < 0.05 else rng.randint(1, 10),
                genre=None if rng.random() < 0.05 else rng.choice(GENRES),
            )
        )
    return tracks


def _ids(recs):
    return [r.track.id for r in recs]


@pytest.mark.parametrize("trial", range(40))
def test_matches_full_scan(trial):
    rng = random.Random(trial)
    tracks = _library(rng, rng.choice([1, 2, 7, 60, 400]))
    index = CandidateIndex(tracks)
    seed = rng.choice(tracks)
    k = rng.choice([1, 3, 5, 10])
    intent = rng.choice([None, *Intent])
    weights = (
        None
        if rng.random() < 0.5
        else Weights(*(rng.uniform(0, 1) for _ in range(4)))
    )

    expected = recommend(seed, tracks, limit=k, weights=weights, intent=intent)
    got, _ = index.top_k(seed, k, weights=weights, intent=intent)

    assert _ids(got) == _ids(expected)
    assert [r.score for r in got] == pytest.approx([r.score for r in expected])


def test_scores_only_a_slice_of_a_large_library():
    rng = random.Random(7)
    tracks = _library(rng, 5000)
    index = CandidateIndex(tracks)
    seed = TrackFeatures(
        id=10_001, title="seed", bpm=122, camelot="8A", energy=6, genre="Afro House"
    )

    got, stats = index.top_k(seed, 5)

    assert _ids(got) == _ids(recommend(seed, tracks, limit=5))
    assert stats.library_size == 5000
    assert stats.scored < 500  # well under 10% of the library
    assert stats.cells_visited < stats.cells_total


def test_seed_with_unknown_bpm_and_key_still_exact():
    rng = random.Random(3)
    tracks = _library(rng, 300)
    index = CandidateIndex(tracks)
    seed = TrackFeatures(id=999, title="mystery")
    got, _ = index.top_k(seed, 5)
    assert _ids(got) == _ids(recommend(seed, tracks, limit=5))


def test_excluded_and_disallowed_tracks_never_returned():
    rng = random.Random(11)
    tracks = _library(rng, 200)
    index = CandidateIndex(tracks)
    seed = tracks[0]
    banned = {t.id for t in tracks[1:50]}

    got, _ = index.top_k(seed, 10, exclude=banned, allow=lambda f: f.id % 2 == 0)

    pool = [t for t in tracks if t.id not in banned and t.id % 2 == 0]
    assert _ids(got) == _ids(recommend(seed, pool, limit=10))
    assert seed.id not in _ids(got)


def test_half_and_double_time_tracks_are_found():
    seed = TrackFeatures(id=1, title="seed", bpm=140, camelot="8A")
    half = TrackFeatures(id=2, title="half", bpm=70, camelot="8A")
    far = TrackFeatures(id=3, title="far", bpm=100, camelot="8A")
    got, _ = CandidateIndex([seed, half, far]).top_k(seed, 1)
    assert _ids(got) == [2]


def test_empty_and_oversized_k():
    seed = TrackFeatures(id=1, title="seed", bpm=120, camelot="1A")
    assert CandidateIndex([]).top_k(seed, 5)[0] == []
    only_seed, _ = CandidateIndex([seed]).top_k(seed, 5)
    assert only_seed == []
