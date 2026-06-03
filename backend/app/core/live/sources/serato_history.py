"""Serato live source: read deck state from ``_Serato_/History/Sessions``.

Serato writes a ``NNNN.session`` file per history session using the same tag
container as crates/`database V2` (``<4-byte name><uint32 len><payload>``). Each
played row is an ``oent`` -> ``adat`` block, where ``adat`` is a flat list of
``<uint32 field_id><uint32 len><payload>`` fields. Field ids were reverse-
engineered against real session files:

    1  row id (u32)        2  file path (utf-16be)   6  title       7  artist
    8  album               9  genre                  15 bpm (u32)   31 deck (u32)
    28 start time (u32)    29 end time (u32)          51 musical key (utf-16be)

The newest ``*.session`` by mtime is the active set; Serato appends/updates it as
the set progresses, so polling it gives near-real-time deck state. Detecting the
*currently* playing row is best-effort: rows whose end time is unset (0) are
treated as on-air; otherwise the most recent row per deck is shown as last-played.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

from app.core.live.sources.base import LiveSource
from app.core.live.state import DeckSignal, LiveSnapshot

_U32 = struct.Struct(">I")

# adat field ids (verified against real Serato history sessions)
F_PATH = 2
F_TITLE = 6
F_ARTIST = 7
F_ALBUM = 8
F_GENRE = 9
F_BPM = 15
F_START = 28
F_END = 29
F_DECK = 31
F_KEY = 51

DEFAULT_SESSIONS_DIR = Path.home() / "Music" / "_Serato_" / "History" / "Sessions"


@dataclass(frozen=True)
class SessionEntry:
    deck: int
    title: str | None = None
    artist: str | None = None
    bpm: float | None = None
    key: str | None = None
    path: str | None = None
    start: int = 0
    end: int = 0


def _decode_str(payload: bytes) -> str | None:
    s = payload.decode("utf-16-be", errors="replace").rstrip("\x00").strip()
    return s or None


def _decode_u32(payload: bytes) -> int | None:
    return _U32.unpack(payload[:4])[0] if len(payload) >= 4 else None


def _decode_adat(payload: bytes) -> dict[int, bytes]:
    fields: dict[int, bytes] = {}
    i, n = 0, len(payload)
    while i + 8 <= n:
        (fid,) = _U32.unpack(payload[i : i + 4])
        (length,) = _U32.unpack(payload[i + 4 : i + 8])
        start, end = i + 8, i + 8 + length
        if end > n:
            break
        fields[fid] = payload[start:end]
        i = end
    return fields


def _decode_outer(raw: bytes) -> list[tuple[str, bytes]]:
    tags: list[tuple[str, bytes]] = []
    i, n = 0, len(raw)
    while i + 8 <= n:
        name = raw[i : i + 4].decode("ascii", errors="replace")
        (length,) = _U32.unpack(raw[i + 4 : i + 8])
        start, end = i + 8, i + 8 + length
        if end > n:
            break
        tags.append((name, raw[start:end]))
        i = end
    return tags


def parse_session(raw: bytes) -> list[SessionEntry]:
    """Parse a Serato ``.session`` byte stream into ordered play entries."""
    entries: list[SessionEntry] = []
    for name, payload in _decode_outer(raw):
        if name != "oent":
            continue
        for sub_name, sub_payload in _decode_outer(payload):
            if sub_name != "adat":
                continue
            f = _decode_adat(sub_payload)
            bpm = _decode_u32(f[F_BPM]) if F_BPM in f else None
            entries.append(
                SessionEntry(
                    deck=_decode_u32(f[F_DECK]) or 0 if F_DECK in f else 0,
                    title=_decode_str(f[F_TITLE]) if F_TITLE in f else None,
                    artist=_decode_str(f[F_ARTIST]) if F_ARTIST in f else None,
                    bpm=float(bpm) if bpm else None,
                    key=_decode_str(f[F_KEY]) if F_KEY in f else None,
                    path=_decode_str(f[F_PATH]) if F_PATH in f else None,
                    start=(_decode_u32(f[F_START]) or 0) if F_START in f else 0,
                    end=(_decode_u32(f[F_END]) or 0) if F_END in f else 0,
                )
            )
    return entries


def current_decks(entries: list[SessionEntry], *, max_decks: int = 4) -> list[DeckSignal]:
    """Best-effort current deck state from parsed session entries.

    On-air rows (end == 0) win; for a closed/historical session we surface the
    most recent row per deck so the booth still reflects the real last-played
    tracks. Result is ordered by deck number.
    """
    if not entries:
        return []
    ordered = sorted(entries, key=lambda e: e.start)
    live = [e for e in ordered if not e.end]
    pool = live if live else ordered[-max_decks * 2 :]

    by_deck: dict[int, SessionEntry] = {}
    for e in pool:
        by_deck[e.deck] = e  # later start overwrites -> latest per deck
    chosen = sorted(by_deck.values(), key=lambda e: e.start)[-max_decks:]

    signals = [
        DeckSignal(
            deck=e.deck if e.deck > 0 else i + 1,
            title=e.title,
            artist=e.artist,
            bpm=e.bpm,
            key=e.key,
            playing=not e.end,
            path=e.path,
            started_at=e.start or None,
        )
        for i, e in enumerate(sorted(chosen, key=lambda e: e.deck))
    ]
    return signals


# Encoder kept minimal — used to build deterministic test fixtures (round-trips
# the verified field ids), not for writing real Serato files.
def _encode_field(fid: int, payload: bytes) -> bytes:
    return _U32.pack(fid) + _U32.pack(len(payload)) + payload


def _encode_outer(name: str, payload: bytes) -> bytes:
    return name.encode("ascii") + _U32.pack(len(payload)) + payload


def encode_session(entries: list[SessionEntry]) -> bytes:
    parts = [_encode_outer("vrsn", "@serato test".encode("utf-16-be"))]
    for e in entries:
        adat = b""
        if e.path:
            adat += _encode_field(F_PATH, e.path.encode("utf-16-be"))
        if e.title:
            adat += _encode_field(F_TITLE, e.title.encode("utf-16-be"))
        if e.artist:
            adat += _encode_field(F_ARTIST, e.artist.encode("utf-16-be"))
        if e.bpm:
            adat += _encode_field(F_BPM, _U32.pack(int(e.bpm)))
        if e.key:
            adat += _encode_field(F_KEY, e.key.encode("utf-16-be"))
        adat += _encode_field(F_DECK, _U32.pack(e.deck))
        adat += _encode_field(F_START, _U32.pack(e.start))
        adat += _encode_field(F_END, _U32.pack(e.end))
        parts.append(_encode_outer("oent", _encode_outer("adat", adat)))
    return b"".join(parts)


class SeratoHistorySource(LiveSource):
    name = "serato"

    def __init__(self, sessions_dir: str | Path | None = None):
        self.dir = Path(sessions_dir) if sessions_dir else DEFAULT_SESSIONS_DIR

    def _newest_session(self) -> Path | None:
        try:
            files = sorted(self.dir.glob("*.session"), key=lambda p: p.stat().st_mtime)
        except OSError:
            return None
        return files[-1] if files else None

    def poll(self) -> LiveSnapshot:
        newest = self._newest_session()
        if newest is None:
            return LiveSnapshot(source=self.name, decks=[])
        try:
            raw = newest.read_bytes()
        except OSError:
            return LiveSnapshot(source=self.name, decks=[])
        return LiveSnapshot(source=self.name, decks=current_decks(parse_session(raw)))
