"""Read and write Serato binary files (``database V2`` and ``.crate``).

Built on the pure tag codec in :mod:`app.core.serato_format`. The database holds
the full track catalog (path + BPM/key/genre/comment/...); crates hold only an
ordered list of file paths that reference tracks in the database.

Serato stores file paths relative to the volume root (no leading slash), e.g.
``Users/me/Music/track.mp3``. We keep that exact string as the join key
(``source_track_id``) and expose a leading-slash absolute path as ``file_path``.
"""
from __future__ import annotations

from app.core import serato_format as sf
from app.services.parsers.base import ParsedTrack

DATABASE_VERSION = "2.0/Serato Scratch LIVE Database"
CRATE_VERSION = "1.0/Serato ScratchLive Crate"

# Serato track-tag -> ParsedTrack string attribute.
_STRING_FIELDS = {
    "tsng": "title",
    "tart": "artist",
    "talb": "album",
    "tgen": "genre",
    "tkey": "musical_key",
    "tcmt": "comment",
}


# --------------------------------------------------------------------------
# Reading
# --------------------------------------------------------------------------


def parse_serato_database(raw: bytes) -> list[ParsedTrack]:
    """Parse a ``database V2`` byte stream into normalized tracks."""
    tracks: list[ParsedTrack] = []
    for name, payload in sf.decode_tags(raw):
        if name != "otrk":
            continue
        fields = {n: p for n, p in sf.decode_tags(payload)}
        rel_path = sf.decode_string(fields["pfil"]) if "pfil" in fields else None
        if rel_path is None:
            continue  # not a database track (e.g. a crate's otrk has only ptrk)

        kwargs: dict[str, object] = {}
        for tag, attr in _STRING_FIELDS.items():
            if tag in fields:
                kwargs[attr] = sf.decode_string(fields[tag]) or None

        track = ParsedTrack(
            title=str(kwargs.pop("title", "") or _basename(rel_path)),
            bpm=_to_float(sf.decode_string(fields["tbpm"])) if "tbpm" in fields else None,
            year=_to_int(sf.decode_string(fields["ttyr"])) if "ttyr" in fields else None,
            duration_seconds=(
                _parse_length(sf.decode_string(fields["tlen"])) if "tlen" in fields else None
            ),
            file_path="/" + rel_path.lstrip("/"),
            source_track_id=rel_path,
            **kwargs,  # type: ignore[arg-type]
        )
        tracks.append(track.finalize())
    return tracks


def parse_serato_crate(raw: bytes) -> list[str]:
    """Return the ordered list of file paths referenced by a ``.crate``."""
    paths: list[str] = []
    for name, payload in sf.decode_tags(raw):
        if name != "otrk":
            continue
        for sub_name, sub_payload in sf.decode_tags(payload):
            if sub_name == "ptrk":
                paths.append(sf.decode_string(sub_payload))
    return paths


def is_serato_binary(raw: bytes) -> bool:
    return raw[:4] == b"vrsn"


# --------------------------------------------------------------------------
# Writing (used by export and to build deterministic test fixtures)
# --------------------------------------------------------------------------


def build_serato_crate(track_paths: list[str]) -> bytes:
    """Build a minimal but valid ``.crate`` referencing ``track_paths``.

    Paths should be volume-relative (no leading slash), matching Serato's own
    storage. Serato fills in default sort/columns when it loads the crate.
    """
    parts = [sf.encode_tag("vrsn", sf.encode_string(CRATE_VERSION))]
    for path in track_paths:
        rel = path.lstrip("/")
        otrk = sf.encode_tag("ptrk", sf.encode_string(rel))
        parts.append(sf.encode_tag("otrk", otrk))
    return b"".join(parts)


def build_serato_database(tracks: list[ParsedTrack]) -> bytes:
    """Serialize tracks into a ``database V2`` byte stream (inverse of parse)."""
    parts = [sf.encode_tag("vrsn", sf.encode_string(DATABASE_VERSION))]
    for t in tracks:
        sub = [sf.encode_tag("ttyp", sf.encode_string("mp3"))]
        rel = (t.file_path or t.source_track_id or t.title).lstrip("/")
        sub.append(sf.encode_tag("pfil", sf.encode_string(rel)))
        for tag, attr in _STRING_FIELDS.items():
            value = getattr(t, attr, None)
            if value:
                sub.append(sf.encode_tag(tag, sf.encode_string(str(value))))
        if t.bpm is not None:
            sub.append(sf.encode_tag("tbpm", sf.encode_string(f"{t.bpm:g}")))
        if t.year is not None:
            sub.append(sf.encode_tag("ttyr", sf.encode_string(str(t.year))))
        if t.duration_seconds is not None:
            sub.append(sf.encode_tag("tlen", sf.encode_string(_format_length(t.duration_seconds))))
        parts.append(sf.encode_tag("otrk", b"".join(sub)))
    return b"".join(parts)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _basename(path: str) -> str:
    return path.replace("\\", "/").rstrip("/").split("/")[-1]


def _to_float(value: str | None) -> float | None:
    if not value:
        return None
    try:
        f = float(value)
        return f if f > 0 else None
    except ValueError:
        return None


def _to_int(value: str | None) -> int | None:
    f = _to_float(value)
    return int(f) if f is not None else None


def _format_length(seconds: int) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes:02d}:{secs:02d}.00"


def _parse_length(value: str | None) -> int | None:
    """Serato length looks like ``mm:ss.xx`` or ``hh:mm:ss``."""
    if not value:
        return None
    head = value.split(".")[0]
    if ":" not in head:
        return _to_int(head)
    try:
        nums = [int(p) for p in head.split(":")]
    except ValueError:
        return None
    seconds = 0
    for n in nums:
        seconds = seconds * 60 + n
    return seconds
