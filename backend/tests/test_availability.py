"""Tests for track availability (missing-file hiding) + planner BPM filtering."""
from __future__ import annotations

from app.core.availability import clear_cache, is_available
from app.models.track import Track
from app.schemas.track import TrackOut


def _import(client, serato_csv):
    return client.post(
        "/api/v1/imports",
        files={"file": ("library.csv", serato_csv, "text/csv")},
        data={"source": "serato", "name": "Test Library"},
    )


# A volume name that is virtually guaranteed never to be mounted.
_UNMOUNTED = "/Volumes/CamelotTestNoSuchVolume123/track.mp3"


class TestAvailability:
    def test_no_path_is_available(self):
        clear_cache()
        assert is_available(None) is True
        assert is_available("") is True

    def test_unmounted_external_volume_is_available(self):
        # Drive is unplugged: we can't confirm the file is gone, so keep it.
        clear_cache()
        assert is_available(_UNMOUNTED) is True

    def test_missing_on_boot_volume_unavailable(self, tmp_path):
        # A non-existent file on the (mounted) boot volume is positively missing.
        clear_cache()
        gone = tmp_path / "gone.mp3"
        assert is_available(str(gone)) is False

    def test_existing_path_available(self, tmp_path):
        clear_cache()
        f = tmp_path / "track.mp3"
        f.write_bytes(b"x")
        assert is_available(str(f)) is True

    def test_file_uri_normalization(self, tmp_path):
        # file://localhost/... rekordbox URIs normalize via _to_fs_path.
        clear_cache()
        f = tmp_path / "track.mp3"
        f.write_bytes(b"x")
        assert is_available(f"file://localhost{f}") is True
        assert is_available("file://localhost" + _UNMOUNTED) is True

    def test_trackout_available_flag(self, tmp_path):
        clear_cache()
        present = TrackOut.model_validate(
            Track(id=1, library_id=1, title="A", file_path=None)
        )
        # Unplugged external drive: kept (available).
        unplugged = TrackOut.model_validate(
            Track(id=2, library_id=1, title="B", file_path=_UNMOUNTED)
        )
        # Genuinely missing on a mounted volume: hidden.
        missing = TrackOut.model_validate(
            Track(id=3, library_id=1, title="C",
                  file_path=str(tmp_path / "gone.mp3"))
        )
        assert present.available is True
        assert unplugged.available is True
        assert missing.available is False
        # file_path is never serialized back out
        assert "file_path" not in present.model_dump()


class TestPlannerBpmFilter:
    def test_bpm_range_restricts_pool(self, client, serato_csv):
        # Fixture BPMs: 124, 125, 123, 138, 118.
        lib = _import(client, serato_csv).json()["library"]["id"]
        resp = client.post(
            "/api/v1/sets/plan",
            json={"library_id": lib, "min_bpm": 123, "max_bpm": 125,
                  "duration_minutes": 20, "curve": "build"},
        )
        assert resp.status_code == 200, resp.text
        bpms = [s["track"]["bpm"] for s in resp.json()["steps"]]
        assert bpms, "expected at least one track in range"
        assert all(123 <= b <= 125 for b in bpms)

    def test_empty_range_errors(self, client, serato_csv):
        lib = _import(client, serato_csv).json()["library"]["id"]
        resp = client.post(
            "/api/v1/sets/plan",
            json={"library_id": lib, "min_bpm": 200, "max_bpm": 210},
        )
        assert resp.status_code == 422


def test_availability_check_can_be_disabled(monkeypatch):
    """With CHECK_FILE_AVAILABILITY=false every track counts as available."""
    from app.core.config import get_settings

    clear_cache()
    get_settings.cache_clear()
    monkeypatch.setenv("CHECK_FILE_AVAILABILITY", "false")
    try:
        assert is_available("file://localhost/Music/definitely_missing.mp3")
    finally:
        get_settings.cache_clear()
        clear_cache()
