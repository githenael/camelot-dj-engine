"""End-to-end API tests against an in-memory SQLite database."""
from __future__ import annotations


def _import(client, serato_csv):
    return client.post(
        "/api/v1/imports",
        files={"file": ("library.csv", serato_csv, "text/csv")},
        data={"source": "serato", "name": "Test Library"},
    )


class TestImportAndQuery:
    def test_health(self, client):
        assert client.get("/health").json() == {"status": "ok"}

    def test_import_then_list(self, client, serato_csv):
        resp = _import(client, serato_csv)
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["tracks_imported"] == 5
        assert body["library"]["source"] == "serato"

        tracks = client.get("/api/v1/tracks").json()
        assert len(tracks) == 5
        assert {t["camelot"] for t in tracks} >= {"8A", "9A"}

    def test_search(self, client, serato_csv):
        _import(client, serato_csv)
        results = client.get("/api/v1/tracks", params={"search": "neon"}).json()
        assert len(results) == 1
        assert results[0]["title"] == "Neon Pulse"

    def test_import_autodetect_rekordbox(self, client, rekordbox_xml):
        resp = client.post(
            "/api/v1/imports",
            files={"file": ("collection.xml", rekordbox_xml, "application/xml")},
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["tracks_imported"] == 5

    def test_unsupported_format(self, client):
        resp = client.post(
            "/api/v1/imports",
            files={"file": ("notes.txt", b"just some text", "text/plain")},
        )
        assert resp.status_code == 422


class TestRecommendations:
    def test_recommend_next(self, client, serato_csv):
        _import(client, serato_csv)
        tracks = client.get("/api/v1/tracks").json()
        seed = next(t for t in tracks if t["title"] == "Midnight Drive")

        resp = client.get(f"/api/v1/recommendations/{seed['id']}", params={"limit": 3})
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["seed"]["id"] == seed["id"]
        recs = data["recommendations"]
        assert 1 <= len(recs) <= 3
        # seed excluded
        assert all(r["track"]["id"] != seed["id"] for r in recs)
        # each recommendation has confidence + reasons + components
        top = recs[0]
        assert 0 <= top["confidence"] <= 100
        assert top["reasons"]
        assert set(top["components"]) == {"bpm", "harmonic", "energy", "genre"}

    def test_recommend_missing_track(self, client):
        assert client.get("/api/v1/recommendations/999999").status_code == 404


class TestLibraryManagement:
    def test_list_with_counts(self, client, serato_csv):
        lib = _import(client, serato_csv).json()["library"]["id"]
        libs = client.get("/api/v1/libraries").json()
        match = next(x for x in libs if x["id"] == lib)
        assert match["track_count"] == 5

    def test_import_summary_counts_tracks(self, client, serato_csv):
        summary = _import(client, serato_csv).json()
        assert summary["library"]["track_count"] == summary["tracks_imported"] == 5

    def test_delete_library_removes_tracks(self, client, serato_csv):
        lib = _import(client, serato_csv).json()["library"]["id"]
        assert client.delete(f"/api/v1/libraries/{lib}").status_code == 204
        assert client.get("/api/v1/tracks").json() == []
        # second delete is a 404
        assert client.delete(f"/api/v1/libraries/{lib}").status_code == 404
