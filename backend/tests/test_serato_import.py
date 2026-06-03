from app.services.parsers import (
    SeratoParser,
    build_serato_crate,
    parse_serato_crate,
    parse_serato_database,
)


class TestSeratoDatabase:
    def test_parses_all_tracks(self, serato_database):
        tracks = parse_serato_database(serato_database)
        assert len(tracks) == 4
        first = next(t for t in tracks if t.title == "Midnight Drive")
        assert first.artist == "Nova"
        assert first.bpm == 124.0
        assert first.genre == "Tech House"
        assert first.musical_key == "8A"
        assert first.camelot == "8A"  # normalized on finalize()
        assert first.comment == "Peak time roller"
        assert first.duration_seconds is not None

    def test_paths_become_join_keys(self, serato_database):
        tracks = parse_serato_database(serato_database)
        ids = {t.source_track_id for t in tracks}
        # Stored relative (no leading slash) to match crate ptrk entries.
        assert "Users/dj/Music/midnight_drive.mp3" in ids
        for t in tracks:
            assert t.file_path.startswith("/")


class TestSeratoCrate:
    def test_parses_ordered_paths(self, serato_crate):
        paths = parse_serato_crate(serato_crate)
        assert paths == [
            "Users/dj/Music/sunset_blvd.mp3",
            "Users/dj/Music/midnight_drive.mp3",
        ]

    def test_crate_write_read_roundtrip(self):
        paths = ["Users/dj/Music/a.mp3", "Users/dj/Music/b.mp3"]
        raw = build_serato_crate(paths)
        assert raw[:4] == b"vrsn"
        assert parse_serato_crate(raw) == paths

    def test_crate_join_to_database(self, serato_database, serato_crate):
        tracks = {t.source_track_id: t for t in parse_serato_database(serato_database)}
        ordered = [tracks[p] for p in parse_serato_crate(serato_crate) if p in tracks]
        assert [t.title for t in ordered] == ["Sunset Boulevard", "Midnight Drive"]


class TestSeratoParserDispatch:
    def test_parser_detects_binary_database(self, serato_database):
        parser = SeratoParser()
        assert parser.can_parse(serato_database, "database V2")
        result = parser.parse(serato_database, "database V2")
        assert len(result.tracks) == 4

    def test_parser_warns_on_metadataless_crate(self, serato_crate):
        result = SeratoParser().parse(serato_crate, "NEW.crate")
        assert result.tracks == []
        assert any("metadata" in w for w in result.warnings)

    def test_csv_still_works(self, serato_csv):
        result = SeratoParser().parse(serato_csv, "library.csv")
        assert len(result.tracks) == 5
