"""Tests for the live deck-awareness engine: sources, matcher, and endpoints."""
from __future__ import annotations

import json

import pytest

import app.services.live.session_service as session_service
from app.core.live import SimulatorSource, build_sequence, parse_now_playing
from app.core.recommendation import TrackFeatures
from app.models.track import Track
from app.services.live.matcher import TrackMatcher


@pytest.fixture(autouse=True)
def _reset_live_session():
    session_service.clear_sessions()
    yield
    session_service.clear_sessions()


def _f(id_: int, **kw) -> TrackFeatures:
    base = dict(title=f"t{id_}", artist="a", bpm=128.0, camelot="8A", energy=5, genre="House")
    base.update(kw)
    return TrackFeatures(id=id_, **base)


# --------------------------------------------------------------- simulator ---
class TestSimulator:
    def test_build_sequence_no_repeats_and_length(self):
        feats = [_f(i, bpm=120.0 + i, camelot="8A") for i in range(1, 9)]
        seq = build_sequence(feats, start_id=1, length=5)
        assert len(seq) == 5
        ids = [f.id for f in seq]
        assert ids[0] == 1
        assert len(set(ids)) == len(ids)

    def test_build_sequence_capped_to_pool(self):
        feats = [_f(1), _f(2)]
        seq = build_sequence(feats, length=10)
        assert len(seq) == 2

    def test_poll_advances_with_clock(self):
        feats = [_f(i) for i in range(1, 6)]
        now = [0.0]
        src = SimulatorSource.from_features(
            feats, interval_seconds=10.0, clock=lambda: now[0], started_at=0.0
        )
        snap0 = src.poll()
        assert snap0.source == "simulator"
        assert snap0.decks[0].deck == 1 and snap0.decks[0].playing is True
        assert snap0.decks[1].deck == 2 and snap0.decks[1].playing is False
        first = snap0.decks[0].track_id

        now[0] = 10.0  # one interval later -> deck 1 advances to the next track
        snap1 = src.poll()
        assert snap1.decks[0].track_id != first
        assert snap1.decks[0].track_id == snap0.decks[1].track_id

    def test_empty_features(self):
        src = SimulatorSource.from_features([])
        assert src.poll().decks == []


# ----------------------------------------------------------- file contract ---
class TestNowPlayingFile:
    def test_parse_full(self):
        snap = parse_now_playing(
            {
                "source": "serato",
                "decks": [
                    {"deck": 1, "title": "A", "artist": "X", "bpm": 124.0, "key": "8A"},
                    {"deck": 2, "title": "B", "playing": False},
                ],
            }
        )
        assert snap.source == "serato"
        assert snap.decks[0].title == "A"
        assert snap.decks[0].bpm == 124.0
        assert snap.decks[1].playing is False

    def test_parse_tolerates_garbage(self):
        snap = parse_now_playing({"decks": "not a list"})
        assert snap.decks == []
        assert snap.source == "file"


# ---------------------------------------------------------------- matcher ---
class TestMatcher:
    def test_match_by_track_id(self):
        t = Track(id=7, library_id=1, title="Whatever", artist="Z")
        m = TrackMatcher([t])
        from app.core.live.state import DeckSignal

        assert m.match(DeckSignal(deck=1, track_id=7)) is t

    def test_match_by_title_artist(self):
        t = Track(id=1, library_id=1, title="Blue Bills", artist="Joey")
        m = TrackMatcher([t])
        from app.core.live.state import DeckSignal

        assert m.match(DeckSignal(deck=1, title="blue bills!", artist="JOEY")) is t

    def test_tie_break_by_bpm(self):
        a = Track(id=1, library_id=1, title="Dup", artist="X", bpm=120, camelot="8A")
        b = Track(id=2, library_id=1, title="Dup", artist="X", bpm=140, camelot="8A")
        m = TrackMatcher([a, b])
        from app.core.live.state import DeckSignal

        assert m.match(DeckSignal(deck=1, title="Dup", bpm=139.0)) is b

    def test_no_match(self):
        m = TrackMatcher([Track(id=1, library_id=1, title="Known")])
        from app.core.live.state import DeckSignal

        assert m.match(DeckSignal(deck=1, title="Unknown thing")) is None

    def test_match_by_path_then_basename(self):
        t = Track(
            id=5,
            library_id=1,
            title="Whatever",
            file_path="/Volumes/MUSIC/house/track.mp3",
        )
        m = TrackMatcher([t])
        from app.core.live.state import DeckSignal

        # exact path wins even with a different reported title
        assert m.match(DeckSignal(deck=1, title="x", path="/Volumes/MUSIC/house/track.mp3")) is t
        # basename fallback when the volume prefix differs
        assert m.match(DeckSignal(deck=1, title="x", path="/Users/me/track.mp3")) is t


# ---------------------------------------------------------- serato history ---
class TestSeratoHistory:
    def _entries(self):
        from app.core.live.sources.serato_history import SessionEntry

        return [
            SessionEntry(deck=1, title="First", artist="A", bpm=124.0, key="8A",
                         path="/Volumes/M/a.mp3", start=100, end=200),
            SessionEntry(deck=2, title="Second", artist="B", bpm=126.0, key="9A",
                         path="/Volumes/M/b.mp3", start=180, end=0),
        ]

    def test_round_trip_parse(self):
        from app.core.live.sources.serato_history import encode_session, parse_session

        parsed = parse_session(encode_session(self._entries()))
        assert len(parsed) == 2
        assert parsed[0].title == "First" and parsed[0].deck == 1
        assert parsed[0].bpm == 124.0 and parsed[0].key == "8A"
        assert parsed[1].artist == "B" and parsed[1].end == 0
        assert parsed[1].path == "/Volumes/M/b.mp3"

    def test_current_decks_prefers_on_air(self):
        from app.core.live.sources.serato_history import current_decks

        decks = current_decks(self._entries())
        # only the on-air row (end == 0) is "playing"
        playing = [d for d in decks if d.playing]
        assert len(playing) == 1 and playing[0].title == "Second"

    def test_current_decks_closed_session_shows_recent(self):
        from app.core.live.sources.serato_history import SessionEntry, current_decks

        closed = [
            SessionEntry(deck=1, title="Old", start=10, end=20),
            SessionEntry(deck=2, title="Recent", start=30, end=40),
        ]
        decks = current_decks(closed)
        titles = {d.title for d in decks}
        assert "Recent" in titles
        assert all(not d.playing for d in decks)  # nothing on-air

    def test_source_empty_when_no_dir(self, tmp_path):
        from app.core.live.sources.serato_history import SeratoHistorySource

        src = SeratoHistorySource(tmp_path / "nope")
        assert src.poll().decks == []

    def test_source_reads_newest_session(self, tmp_path):
        from app.core.live.sources.serato_history import (
            SeratoHistorySource,
            encode_session,
        )

        (tmp_path / "1.session").write_bytes(encode_session(self._entries()))
        src = SeratoHistorySource(tmp_path)
        snap = src.poll()
        assert snap.source == "serato"
        assert any(d.title == "Second" for d in snap.decks)


# --------------------------------------------------------------- endpoints ---
def _import(client, serato_csv):
    client.post(
        "/api/v1/imports",
        files={"file": ("library.csv", serato_csv, "text/csv")},
        data={"source": "serato", "name": "Live Test"},
    )
    return client.get("/api/v1/tracks").json()


class TestLiveEndpoints:
    def test_state_inactive_by_default(self, client):
        resp = client.get("/api/v1/live/state")
        assert resp.status_code == 200
        assert resp.json()["active"] is False

    def test_simulator_start_and_state(self, client, serato_csv):
        tracks = _import(client, serato_csv)
        library_id = tracks[0]["library_id"]

        resp = client.post(
            "/api/v1/live/start",
            json={"source": "simulator", "library_id": library_id},
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["active"] is True
        assert data["source_kind"] == "simulator"
        assert 1 <= len(data["decks"]) <= 2
        # simulator knows the library, so decks resolve to real tracks
        assert all(d["matched"] for d in data["decks"])
        assert data["decks"][0]["track"] is not None

        state = client.get("/api/v1/live/state").json()
        assert state["active"] is True

        stop = client.post("/api/v1/live/stop").json()
        assert stop["active"] is False

    def test_file_source_resolves_reported_track(self, client, serato_csv, tmp_path):
        tracks = _import(client, serato_csv)
        library_id = tracks[0]["library_id"]
        target = tracks[0]

        np = tmp_path / "now_playing.json"
        np.write_text(
            json.dumps(
                {
                    "source": "serato",
                    "decks": [
                        {"deck": 1, "title": target["title"], "artist": target["artist"]}
                    ],
                }
            )
        )

        resp = client.post(
            "/api/v1/live/start",
            json={"source": "file", "library_id": library_id, "file_path": str(np)},
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["source"] == "serato"
        assert data["decks"][0]["track"]["id"] == target["id"]

    def test_start_unknown_library_404(self, client):
        resp = client.post(
            "/api/v1/live/start",
            json={"source": "simulator", "library_id": 999999},
        )
        assert resp.status_code == 404

    def test_start_rejects_unknown_source(self, client, serato_csv):
        tracks = _import(client, serato_csv)
        resp = client.post(
            "/api/v1/live/start",
            json={"source": "nope", "library_id": tracks[0]["library_id"]},
        )
        assert resp.status_code == 422  # rejected by the schema's Literal
