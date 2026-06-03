"""Pure codec for Serato's tag-based binary format (no I/O).

Serato ``database V2`` files and ``.crate`` files share one container format:

    <4-byte ASCII tag name><4-byte big-endian uint32 length><payload>

Payloads are typed by the tag's first letter:

- ``o`` (e.g. ``otrk``, ``ovct``): a container whose payload is more tags.
- ``t`` / ``p`` (e.g. ``tsng``, ``pfil``, ``ptrk``): a UTF-16BE string.
- ``u`` (e.g. ``utme``): a big-endian uint32.
- ``b`` (e.g. ``bhrt``): a single byte / boolean.
- ``vrsn``: a UTF-16BE version string.

This module only encodes/decodes bytes; mapping tags to tracks lives in the
Serato parser. Keeping it pure makes it trivial to unit-test and round-trip.
"""
from __future__ import annotations

import struct
from collections.abc import Iterable

_HEADER = struct.Struct(">I")


def decode_tags(raw: bytes) -> list[tuple[str, bytes]]:
    """Decode a flat sequence of (name, payload) tags.

    Truncated/garbage trailing bytes are ignored rather than raising, which
    matches how DJ software tolerates partially written files.
    """
    tags: list[tuple[str, bytes]] = []
    i, n = 0, len(raw)
    while i + 8 <= n:
        name = raw[i : i + 4].decode("ascii", errors="replace")
        (length,) = _HEADER.unpack(raw[i + 4 : i + 8])
        start = i + 8
        end = start + length
        if end > n:
            break
        tags.append((name, raw[start:end]))
        i = end
    return tags


def encode_tag(name: str, payload: bytes) -> bytes:
    if len(name) != 4:
        raise ValueError(f"Serato tag name must be 4 chars, got {name!r}")
    return name.encode("ascii") + _HEADER.pack(len(payload)) + payload


def encode_tags(tags: Iterable[tuple[str, bytes]]) -> bytes:
    return b"".join(encode_tag(name, payload) for name, payload in tags)


def decode_string(payload: bytes) -> str:
    return payload.decode("utf-16-be", errors="replace")


def encode_string(s: str) -> bytes:
    return s.encode("utf-16-be")


def decode_u32(payload: bytes) -> int | None:
    if len(payload) < 4:
        return None
    (value,) = _HEADER.unpack(payload[:4])
    return value


def encode_u32(value: int) -> bytes:
    return _HEADER.pack(value)
