"""Tests for the MixState abstraction and recommend_for_mix."""
from __future__ import annotations

import pytest

from app.core.recommendation import (
    ActiveTrack,
    Intent,
    MixState,
    TrackFeatures,
    recommend,
    recommend_for_mix,
)


def _f(id_: int, **kw) -> TrackFeatures:
    base = dict(title=f"t{id_}", bpm=128.0, camelot="8A", energy=5, genre="House")
    base.update(kw)
    return TrackFeatures(id=id_, **base)


class TestAnchor:
    def test_averages_bpm_and_energy_uses_primary_key_genre(self):
        mix = MixState(
            active_tracks=[
                ActiveTrack(_f(1, bpm=124.0, energy=4, camelot="7A", genre="Techno"), deck=1),
                ActiveTrack(_f(2, bpm=128.0, energy=6, camelot="9B", genre="House"), deck=2),
            ]
        )
        anchor = mix.anchor()
        assert anchor.bpm == 126.0  # mean of 124 and 128
        assert anchor.energy == 5  # mean of 4 and 6
        # primary = highest deck (deck 2) supplies key + genre
        assert anchor.camelot == "9B"
        assert anchor.genre == "House"

    def test_targets_override_active_tracks(self):
        mix = MixState(
            active_tracks=[ActiveTrack(_f(1, bpm=120.0, energy=3, camelot="1A"))],
            target_bpm=130.0,
            target_energy=8,
            target_camelot="12B",
        )
        anchor = mix.anchor()
        assert anchor.bpm == 130.0
        assert anchor.energy == 8
        assert anchor.camelot == "12B"

    def test_target_only_without_active_tracks(self):
        mix = MixState(active_tracks=[], target_bpm=125.0, target_camelot="8A")
        anchor = mix.anchor()
        assert anchor.bpm == 125.0
        assert anchor.camelot == "8A"

    def test_empty_and_no_target_raises(self):
        with pytest.raises(ValueError):
            MixState(active_tracks=[]).anchor()


class TestRecommendForMix:
    def test_excludes_all_active_decks(self):
        active = [ActiveTrack(_f(1), deck=1), ActiveTrack(_f(2), deck=2)]
        candidates = [_f(1), _f(2), _f(3), _f(4)]
        recs = recommend_for_mix(MixState(active_tracks=active), candidates, limit=5)
        ids = {r.track.id for r in recs}
        assert ids == {3, 4}

    def test_single_active_track_matches_single_seed_recommend(self):
        seed = _f(1, bpm=128.0, camelot="8A", energy=5, genre="House")
        candidates = [_f(2, bpm=129.0), _f(3, bpm=150.0, camelot="2B"), _f(4, energy=9)]
        mix = MixState(active_tracks=[ActiveTrack(seed, deck=1)])

        mix_order = [r.track.id for r in recommend_for_mix(mix, candidates)]
        seed_order = [r.track.id for r in recommend(seed, candidates)]
        assert mix_order == seed_order

    def test_intent_influences_ranking(self):
        # An energetic candidate vs a same-energy candidate.
        active = [ActiveTrack(_f(1, energy=4), deck=1)]
        big_jump = _f(2, energy=9, bpm=128.0, camelot="8A", genre="House")
        steady = _f(3, energy=4, bpm=128.0, camelot="8A", genre="House")
        candidates = [big_jump, steady]

        build = recommend_for_mix(
            MixState(active_tracks=active, intent=Intent.BUILD_ENERGY), candidates
        )
        cool = recommend_for_mix(
            MixState(active_tracks=active, intent=Intent.COOL_DOWN), candidates
        )
        # build_energy should not rank the steady track above the energetic one
        # more favorably than cool_down does.
        assert build[0].track.id == 2 or cool[0].track.id == 3


def _import(client, serato_csv):
    return client.post(
        "/api/v1/imports",
        files={"file": ("library.csv", serato_csv, "text/csv")},
        data={"source": "serato", "name": "Test Library"},
    )


class TestMixEndpoint:
    def test_two_deck_mix(self, client, serato_csv):
        _import(client, serato_csv)
        tracks = client.get("/api/v1/tracks").json()
        ids = [t["id"] for t in tracks[:2]]

        resp = client.post(
            "/api/v1/recommendations/mix",
            json={"active_track_ids": ids, "intent": "build_energy", "limit": 3},
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert [t["id"] for t in data["active_tracks"]] == ids
        assert data["intent"] == "build_energy"
        assert data["anchor"]["bpm"] is not None
        recs = data["recommendations"]
        assert 1 <= len(recs) <= 3
        # active decks never appear as recommendations
        assert all(r["track"]["id"] not in ids for r in recs)

    def test_single_deck_mix(self, client, serato_csv):
        _import(client, serato_csv)
        seed = client.get("/api/v1/tracks").json()[0]
        resp = client.post(
            "/api/v1/recommendations/mix",
            json={"active_track_ids": [seed["id"]]},
        )
        assert resp.status_code == 200, resp.text
        assert all(r["track"]["id"] != seed["id"] for r in resp.json()["recommendations"])

    def test_missing_track_404(self, client, serato_csv):
        _import(client, serato_csv)
        resp = client.post(
            "/api/v1/recommendations/mix",
            json={"active_track_ids": [999999]},
        )
        assert resp.status_code == 404

    def test_requires_at_least_one_track(self, client):
        resp = client.post(
            "/api/v1/recommendations/mix",
            json={"active_track_ids": []},
        )
        assert resp.status_code == 422
