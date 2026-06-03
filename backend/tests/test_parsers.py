from app.services.parsers import RekordboxParser, SeratoParser


class TestRekordboxParser:
    def test_can_parse(self, rekordbox_xml):
        assert RekordboxParser().can_parse(rekordbox_xml, "collection.xml")

    def test_parses_tracks(self, rekordbox_xml):
        result = RekordboxParser().parse(rekordbox_xml, "collection.xml")
        assert len(result.tracks) == 5
        first = result.tracks[0]
        assert first.title == "Midnight Drive"
        assert first.artist == "Nova"
        assert first.bpm == 124.0
        assert first.musical_key == "Am"
        assert first.camelot == "8A"  # normalized on finalize()
        assert first.energy is not None  # derived from BPM

    def test_parses_playlists(self, rekordbox_xml):
        result = RekordboxParser().parse(rekordbox_xml, "collection.xml")
        assert len(result.playlists) == 1
        assert result.playlists[0].name == "Warm Up"
        assert result.playlists[0].track_source_ids == ["5", "3", "1"]

    def test_decodes_file_location(self, rekordbox_xml):
        result = RekordboxParser().parse(rekordbox_xml, "collection.xml")
        assert result.tracks[0].file_path.endswith("midnight_drive.mp3")

    def test_parses_comment(self, rekordbox_xml):
        result = RekordboxParser().parse(rekordbox_xml, "collection.xml")
        assert result.tracks[0].comment == "Peak time roller"


class TestSeratoParser:
    def test_can_parse(self, serato_csv):
        assert SeratoParser().can_parse(serato_csv, "library.csv")

    def test_parses_tracks(self, serato_csv):
        result = SeratoParser().parse(serato_csv, "library.csv")
        assert len(result.tracks) == 5
        first = result.tracks[0]
        assert first.title == "Midnight Drive"
        assert first.bpm == 124.0
        assert first.camelot == "8A"  # already Camelot in this export
        assert first.energy == 6  # explicit energy column respected

    def test_parses_duration_mmss(self, serato_csv):
        result = SeratoParser().parse(serato_csv, "library.csv")
        assert result.tracks[0].duration_seconds == 320  # 5:20

    def test_parses_comment(self, serato_csv):
        result = SeratoParser().parse(serato_csv, "library.csv")
        assert result.tracks[0].comment == "Peak time roller"
        assert result.tracks[1].comment is None  # empty cell -> None

    def test_does_not_claim_xml(self, rekordbox_xml):
        assert not SeratoParser().can_parse(rekordbox_xml, "collection.xml")
