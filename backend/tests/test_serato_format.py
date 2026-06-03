from app.core import serato_format as sf


class TestTagCodec:
    def test_roundtrip_flat_tags(self):
        tags = [("tsng", sf.encode_string("Title")), ("tbpm", sf.encode_string("124"))]
        raw = sf.encode_tags(tags)
        decoded = sf.decode_tags(raw)
        assert decoded == tags

    def test_string_roundtrip_utf16be(self):
        payload = sf.encode_string("Café — déjà vu")
        assert sf.decode_string(payload) == "Café — déjà vu"
        # Serato strings are UTF-16BE specifically.
        assert payload == "Café — déjà vu".encode("utf-16-be")

    def test_u32_roundtrip(self):
        assert sf.decode_u32(sf.encode_u32(305419896)) == 305419896

    def test_nested_container(self):
        inner = sf.encode_tags([("ptrk", sf.encode_string("Users/dj/a.mp3"))])
        raw = sf.encode_tag("otrk", inner)
        (name, payload) = sf.decode_tags(raw)[0]
        assert name == "otrk"
        assert sf.decode_tags(payload) == [("ptrk", sf.encode_string("Users/dj/a.mp3"))]

    def test_truncated_tail_is_ignored(self):
        good = sf.encode_tag("tsng", sf.encode_string("ok"))
        decoded = sf.decode_tags(good + b"\x00\x01\x02")
        assert decoded == [("tsng", sf.encode_string("ok"))]

    def test_invalid_tag_name_length_raises(self):
        try:
            sf.encode_tag("toolong", b"")
        except ValueError:
            return
        raise AssertionError("expected ValueError for non-4-char tag name")
