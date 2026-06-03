from app.core.music_theory import is_valid_camelot, normalize_key, parse_camelot


class TestNormalizeKey:
    def test_note_name_minor(self):
        assert normalize_key("Am") == "8A"
        assert normalize_key("A min") == "8A"
        assert normalize_key("A minor") == "8A"
        assert normalize_key("Amin") == "8A"

    def test_note_name_major(self):
        assert normalize_key("C") == "8B"
        assert normalize_key("C maj") == "8B"
        assert normalize_key("G major") == "9B"

    def test_sharps_and_flats_enharmonic(self):
        assert normalize_key("F#m") == "11A"
        assert normalize_key("Gbm") == "11A"  # enharmonic with F#m
        assert normalize_key("Db") == "3B"
        assert normalize_key("C#") == "3B"

    def test_already_camelot(self):
        assert normalize_key("8A") == "8A"
        assert normalize_key("11b") == "11B"

    def test_unknown(self):
        assert normalize_key("") is None
        assert normalize_key(None) is None
        assert normalize_key("not a key") is None

    def test_full_minor_wheel(self):
        expected = {
            "Abm": "1A", "Ebm": "2A", "Bbm": "3A", "Fm": "4A",
            "Cm": "5A", "Gm": "6A", "Dm": "7A", "Am": "8A",
            "Em": "9A", "Bm": "10A", "F#m": "11A", "C#m": "12A",
        }
        for key, code in expected.items():
            assert normalize_key(key) == code


class TestParseCamelot:
    def test_parse(self):
        assert parse_camelot("8A") == (8, "A")
        assert parse_camelot("12B") == (12, "B")

    def test_invalid(self):
        assert parse_camelot("13A") is None
        assert parse_camelot(None) is None

    def test_is_valid(self):
        assert is_valid_camelot("8A")
        assert not is_valid_camelot("0A")
        assert not is_valid_camelot("8C")
