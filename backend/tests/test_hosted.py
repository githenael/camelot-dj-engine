"""The hosted version: private workspaces, nothing read from the server's disk,
and live sync reported by the visitor's own computer."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, inspect, text

from app.core.config import Settings, get_settings
from app.core.live.sources.serato_history import SessionEntry, encode_session
from app.db.session import add_missing_columns
from app.models.track import Library
from app.services.ingestion import delete_expired_libraries
from app.services.live import session_service

ANA = {"X-Camelot-Workspace": "ana-000000000000000000000"}
BEN = {"X-Camelot-Workspace": "ben-000000000000000000000"}


@pytest.fixture(autouse=True)
def _hosted(monkeypatch):
    monkeypatch.setenv("HOSTED", "true")
    get_settings.cache_clear()
    session_service.clear_sessions()
    yield
    session_service.clear_sessions()
    get_settings.cache_clear()


def _sample(client, who):
    res = client.post("/api/v1/imports/sample", headers=who)
    assert res.status_code == 201, res.text
    return res.json()["library"]["id"]


def _tracks(client, who):
    return client.get("/api/v1/tracks", headers=who).json()


def _session(client, who, *entries):
    return client.post(
        "/api/v1/live/serato-session",
        headers={**who, "Content-Type": "application/octet-stream"},
        content=encode_session(list(entries)),
    )


class TestWorkspaces:
    @pytest.mark.parametrize("headers", [{}, {"X-Camelot-Workspace": "short"},
                                         {"X-Camelot-Workspace": "local"}])
    def test_needs_a_real_workspace_id(self, client, headers):
        assert client.get("/api/v1/libraries", headers=headers).status_code == 400

    def test_one_visitor_cannot_reach_anothers_library(self, client):
        library_id = _sample(client, ANA)
        track_id = _tracks(client, ANA)[0]["id"]

        assert client.get("/api/v1/libraries", headers=BEN).json() == []
        assert _tracks(client, BEN) == []
        by_library = client.get(f"/api/v1/tracks?library_id={library_id}", headers=BEN)
        assert by_library.json() == []
        for method, url, body in [
            ("GET", f"/api/v1/tracks/{track_id}", None),
            ("GET", f"/api/v1/recommendations/{track_id}", None),
            ("POST", "/api/v1/recommendations/mix", {"active_track_ids": [track_id]}),
            ("POST", "/api/v1/sets/plan", {"library_id": library_id}),
            ("POST", "/api/v1/export", {"track_ids": [track_id], "format": "rekordbox"}),
            ("POST", "/api/v1/live/start", {"source": "simulator", "library_id": library_id}),
            ("DELETE", f"/api/v1/libraries/{library_id}", None),
        ]:
            res = client.request(method, url, json=body, headers=BEN)
            assert res.status_code == 404, (method, url, res.status_code)
        assert len(_tracks(client, ANA)) > 50  # untouched, delete included

    def test_loading_the_sample_twice_keeps_one_copy(self, client):
        _sample(client, ANA)
        _sample(client, ANA)
        assert len(client.get("/api/v1/libraries", headers=ANA).json()) == 1

    def test_library_limit(self, client, serato_csv, monkeypatch):
        monkeypatch.setattr(get_settings(), "max_libraries_per_workspace", 1)

        def upload(name, replace="false"):
            return client.post(
                "/api/v1/imports", headers=ANA,
                files={"file": ("a.csv", serato_csv, "text/csv")},
                data={"source": "serato", "name": name, "replace": replace},
            ).status_code

        assert upload("one") == 201
        assert upload("two") == 409
        assert upload("one", replace="true") == 201

    def test_old_libraries_are_deleted(self, client, db_session):
        old = _sample(client, ANA)
        new = _sample(client, BEN)
        db_session.get(Library, old).created_at = datetime.now(UTC) - timedelta(days=31)
        db_session.commit()
        assert delete_expired_libraries(db_session) == 1
        assert db_session.get(Library, old) is None
        assert db_session.get(Library, new) is not None


class TestServerDiskIsOffLimits:
    def test_local_import(self, client):
        res = client.post("/api/v1/imports/local", headers=ANA, json={"path": "/etc/passwd"})
        assert res.status_code == 403

    @pytest.mark.parametrize("source", ["file", "serato"])
    def test_disk_live_sources(self, client, source):
        library_id = _sample(client, ANA)
        res = client.post(
            "/api/v1/live/start", headers=ANA,
            json={"source": source, "library_id": library_id, "file_path": "/etc"},
        )
        assert res.status_code == 400

    def test_tracks_are_never_hidden_as_missing(self, client):
        _sample(client, ANA)
        assert all(t["available"] for t in _tracks(client, ANA))


class TestSeratoFromTheBrowser:
    def test_follows_the_set(self, client):
        _sample(client, ANA)
        first, second = _tracks(client, ANA)[:2]

        def entry(t, deck, start, end=0):
            return SessionEntry(
                deck=deck, title=t["title"], artist=t["artist"], start=start, end=end
            )

        res = _session(client, ANA, entry(first, 1, 100))
        assert [d["track"]["id"] for d in res.json()["decks"]] == [first["id"]]

        _session(client, ANA, entry(first, 1, 100, end=300), entry(second, 2, 280))
        state = client.get("/api/v1/live/state", headers=ANA).json()
        assert [(d["deck"], d["track"]["id"]) for d in state["decks"]] == [(2, second["id"])]
        assert state["seconds_since_push"] < 5

        # and nobody else sees it
        assert client.get("/api/v1/live/state", headers=BEN).json()["active"] is False

    def test_match_appears_once_the_library_is_imported(self, client):
        entry = SessionEntry(deck=1, title="Neon Pulse", start=1)
        assert _session(client, ANA, entry).json()["decks"][0]["matched"] is False
        _sample(client, ANA)
        state = client.get("/api/v1/live/state", headers=ANA).json()
        assert state["decks"][0]["track"]["title"] == "Neon Pulse"

    def test_match_goes_when_the_library_is_deleted(self, client):
        library_id = _sample(client, ANA)
        entry = SessionEntry(deck=1, title="Neon Pulse", start=1)
        assert _session(client, ANA, entry).json()["decks"][0]["matched"] is True
        client.delete(f"/api/v1/libraries/{library_id}", headers=ANA)
        state = client.get("/api/v1/live/state", headers=ANA).json()
        assert state["decks"][0]["matched"] is False

    def test_rejects_other_files(self, client):
        res = client.post(
            "/api/v1/live/serato-session", headers=ANA, content=b"not a session file"
        )
        assert res.status_code == 422


class TestRekordboxHelper:
    def test_page_and_helper_can_start_in_either_order(self, client):
        _sample(client, ANA)
        push = {"decks": [{"deck": 1, "title": "Red Earth"}]}
        assert client.post("/api/v1/live/push", headers=ANA, json=push).status_code == 200
        started = client.post(
            "/api/v1/live/start", headers=ANA, json={"source": "rekordbox"}
        ).json()
        assert started["decks"][0]["track"]["title"] == "Red Earth"

    def test_waiting_is_distinguishable_from_connected(self, client):
        started = client.post(
            "/api/v1/live/start", headers=ANA, json={"source": "rekordbox"}
        ).json()
        assert started["active"] and started["seconds_since_push"] is None


def test_database_made_before_workspaces_is_upgraded():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE libraries (id INTEGER PRIMARY KEY, name VARCHAR(255))"))
        conn.execute(text("INSERT INTO libraries (name) VALUES ('mine')"))
    add_missing_columns(engine)
    add_missing_columns(engine)  # running again is harmless
    with engine.connect() as conn:
        assert conn.execute(text("SELECT workspace FROM libraries")).scalar_one() == "local"
    assert "ix_libraries_workspace" in {
        i["name"] for i in inspect(engine).get_indexes("libraries")
    }


@pytest.mark.parametrize("scheme", ["postgres://", "postgresql://"])
def test_plain_postgres_urls_use_our_driver(scheme):
    url = Settings(database_url=f"{scheme}u:p@h:5432/d").effective_database_url
    assert url == "postgresql+psycopg://u:p@h:5432/d"
