"""Tests for export generation and the /export endpoint."""
from __future__ import annotations

from app.models.track import Track
from app.services.export.rekordbox_xml import build_rekordbox_xml
from app.services.export.serato_crate import build_serato_crate_export
from app.services.parsers import RekordboxParser, parse_serato_crate


def _tracks() -> list[Track]:
    return [
        Track(
            id=1, library_id=1, title="Midnight Drive", artist="Nova", genre="Tech House",
            bpm=124.0, musical_key="Am", camelot="8A", duration_seconds=320, year=2021,
            comment="Peak time roller", file_path="/Users/dj/Music/midnight_drive.mp3",
        ),
        Track(
            id=2, library_id=1, title="Neon Pulse", artist="Vektor", genre="Tech House",
            bpm=125.0, musical_key="Em", camelot="9A", duration_seconds=300, year=2022,
            file_path="/Users/dj/Music/neon_pulse.mp3",
        ),
    ]


class TestRekordboxExport:
    def test_roundtrips_through_importer(self):
        xml = build_rekordbox_xml(_tracks(), "Camelot Mix")
        parsed = RekordboxParser().parse(xml, "export.xml")
        assert [t.title for t in parsed.tracks] == ["Midnight Drive", "Neon Pulse"]
        assert parsed.tracks[0].bpm == 124.0
        assert parsed.tracks[0].camelot == "8A"
        assert parsed.tracks[0].comment == "Peak time roller"

    def test_includes_playlist_node(self):
        xml = build_rekordbox_xml(_tracks(), "My Set").decode("utf-8")
        assert 'Name="My Set"' in xml
        assert 'Type="1"' in xml  # a playlist node


class TestSeratoCrateExport:
    def test_paths_round_trip(self):
        raw = build_serato_crate_export(_tracks())
        assert raw[:4] == b"vrsn"
        assert parse_serato_crate(raw) == [
            "Users/dj/Music/midnight_drive.mp3",
            "Users/dj/Music/neon_pulse.mp3",
        ]


class TestExportEndpoint:
    def _import(self, client, serato_csv):
        return client.post(
            "/api/v1/imports",
            files={"file": ("library.csv", serato_csv, "text/csv")},
            data={"source": "serato"},
        )

    def test_export_rekordbox(self, client, serato_csv):
        self._import(client, serato_csv)
        ids = [t["id"] for t in client.get("/api/v1/tracks").json()][:3]
        resp = client.post(
            "/api/v1/export", json={"track_ids": ids, "format": "rekordbox", "name": "Set A"}
        )
        assert resp.status_code == 200, resp.text
        assert resp.headers["content-type"].startswith("application/xml")
        assert "Set A.xml" in resp.headers["content-disposition"]
        assert b"DJ_PLAYLISTS" in resp.content

    def test_export_serato(self, client, serato_csv):
        self._import(client, serato_csv)
        ids = [t["id"] for t in client.get("/api/v1/tracks").json()][:2]
        resp = client.post(
            "/api/v1/export", json={"track_ids": ids, "format": "serato"}
        )
        assert resp.status_code == 200, resp.text
        assert resp.content[:4] == b"vrsn"
        assert ".crate" in resp.headers["content-disposition"]

    def test_export_unknown_ids_404(self, client):
        resp = client.post(
            "/api/v1/export", json={"track_ids": [999999], "format": "serato"}
        )
        assert resp.status_code == 404
