"""Tests for energy-curve modeling and the beam-search set planner."""
from __future__ import annotations

from app.core.planning import EnergyCurve, energy_targets, plan_set
from app.core.recommendation import TrackFeatures


class TestEnergyCurve:
    def test_length_and_anchor(self):
        t = energy_targets(EnergyCurve.BUILD, 5, start_energy=3)
        assert len(t) == 5
        assert t[0] == 3.0

    def test_build_rises(self):
        t = energy_targets(EnergyCurve.BUILD, 6, start_energy=3)
        assert t[-1] > t[0]
        assert t == sorted(t)  # monotonically non-decreasing

    def test_cooldown_falls(self):
        t = energy_targets(EnergyCurve.COOLDOWN, 6, start_energy=8)
        assert t[-1] < t[0]
        assert t == sorted(t, reverse=True)

    def test_peak_arcs(self):
        t = energy_targets(EnergyCurve.PEAK, 9, start_energy=4)
        peak = max(t)
        assert t.index(peak) not in (0, len(t) - 1)  # peak is in the middle
        assert t[-1] < peak

    def test_steady_holds(self):
        t = energy_targets(EnergyCurve.STEADY, 5, start_energy=6)
        assert all(abs(v - 6.0) < 0.001 for v in t)

    def test_bounds(self):
        for curve in EnergyCurve:
            for v in energy_targets(curve, 10, start_energy=5):
                assert 1.0 <= v <= 10.0


def _pool(n: int) -> list[TrackFeatures]:
    genres = ["Deep House", "Tech House", "House", "Techno", "Trance"]
    out = []
    for i in range(n):
        out.append(
            TrackFeatures(
                id=i + 1,
                title=f"Track {i + 1}",
                bpm=120.0 + i,
                camelot=f"{(i % 12) + 1}A",
                energy=(i % 10) + 1,
                genre=genres[i % len(genres)],
            )
        )
    return out


class TestPlanSet:
    def test_no_repeats_and_length(self):
        pool = _pool(12)
        start = pool[0]
        plan = plan_set(start, pool, length=6, curve=EnergyCurve.BUILD)
        ids = [s.track.id for s in plan.steps]
        assert len(ids) == 6
        assert len(set(ids)) == 6  # no track used twice
        assert ids[0] == start.id

    def test_opener_has_no_transition_rest_do(self):
        pool = _pool(8)
        plan = plan_set(pool[0], pool, length=5, curve=EnergyCurve.BUILD)
        assert plan.steps[0].transition is None
        assert all(s.transition is not None for s in plan.steps[1:])

    def test_length_capped_to_pool(self):
        pool = _pool(4)
        plan = plan_set(pool[0], pool, length=20, curve=EnergyCurve.BUILD)
        assert len(plan.steps) == 4  # can't exceed available tracks

    def test_targets_follow_curve(self):
        pool = _pool(10)
        plan = plan_set(pool[0], pool, length=6, curve=EnergyCurve.COOLDOWN)
        targets = [s.target_energy for s in plan.steps]
        assert targets == sorted(targets, reverse=True)


def _import(client, serato_csv):
    return client.post(
        "/api/v1/imports",
        files={"file": ("library.csv", serato_csv, "text/csv")},
        data={"source": "serato", "name": "Test Library"},
    )


class TestPlanEndpoint:
    def test_plan_a_set(self, client, serato_csv):
        lib = _import(client, serato_csv).json()["library"]["id"]
        resp = client.post(
            "/api/v1/sets/plan",
            json={
                "library_id": lib,
                "start_genre": "Disco",
                "end_genre": "Techno",
                "duration_minutes": 20,
                "curve": "build",
            },
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["curve"] == "build"
        assert data["track_count"] == len(data["steps"]) >= 2
        ids = [s["track"]["id"] for s in data["steps"]]
        assert len(set(ids)) == len(ids)  # unique
        assert data["steps"][0]["transition"] is None
        assert data["steps"][1]["transition"]["reasons"]

    def test_missing_library(self, client):
        resp = client.post("/api/v1/sets/plan", json={"library_id": 999999})
        assert resp.status_code == 404

    def test_start_track_outside_library(self, client, serato_csv):
        lib = _import(client, serato_csv).json()["library"]["id"]
        resp = client.post(
            "/api/v1/sets/plan",
            json={"library_id": lib, "start_track_id": 999999},
        )
        assert resp.status_code == 404
