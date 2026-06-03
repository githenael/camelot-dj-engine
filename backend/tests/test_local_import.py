"""Tests for local-first, path-based import (Serato folder + single file)."""
from __future__ import annotations

from pathlib import Path

from app.services.ingestion import IngestionService
from app.services.serato_library import read_serato_folder


def _make_serato_tree(root: Path, database: bytes, crate: bytes) -> Path:
    serato = root / "Music" / "_Serato_"
    (serato / "Subcrates").mkdir(parents=True)
    (serato / "database V2").write_bytes(database)
    (serato / "Subcrates" / "My Set.crate").write_bytes(crate)
    return root / "Music"


class TestReadSeratoFolder:
    def test_reads_db_and_crates(self, tmp_path, serato_database, serato_crate):
        music = _make_serato_tree(tmp_path, serato_database, serato_crate)
        result = read_serato_folder(music)
        assert len(result.tracks) == 4
        assert len(result.playlists) == 1
        assert result.playlists[0].name == "My Set"
        assert result.playlists[0].track_source_ids[0].endswith("sunset_blvd.mp3")

    def test_missing_serato_dir_raises(self, tmp_path):
        try:
            read_serato_folder(tmp_path)
        except FileNotFoundError:
            return
        raise AssertionError("expected FileNotFoundError")


class TestLocalImportEndpoint:
    def test_import_serato_folder(self, client, tmp_path, serato_database, serato_crate):
        music = _make_serato_tree(tmp_path, serato_database, serato_crate)
        resp = client.post("/api/v1/imports/local", json={"path": str(music)})
        assert resp.status_code == 201, resp.text
        assert resp.json()["tracks_imported"] == 4

        tracks = client.get("/api/v1/tracks").json()
        assert {t["title"] for t in tracks} >= {"Midnight Drive", "Sunset Boulevard"}

    def test_import_local_file(self, client, tmp_path, rekordbox_xml):
        path = tmp_path / "collection.xml"
        path.write_bytes(rekordbox_xml)
        resp = client.post("/api/v1/imports/local", json={"path": str(path)})
        assert resp.status_code == 201, resp.text
        assert resp.json()["library"]["source"] == "rekordbox"

    def test_missing_path_422(self, client):
        resp = client.post("/api/v1/imports/local", json={"path": "/nope/missing"})
        assert resp.status_code == 422


class TestServiceFolderPlaylists:
    def test_playlist_persisted(self, db_session, tmp_path, serato_database, serato_crate):
        music = _make_serato_tree(tmp_path, serato_database, serato_crate)
        service = IngestionService(db_session)
        library_id, parsed = service.import_local_path(str(music))
        db_session.commit()
        assert len(parsed.playlists) == 1
        assert library_id is not None
