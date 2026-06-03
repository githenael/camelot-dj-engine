"""Pure music-theory helpers: normalize musical keys to Camelot codes.

The Camelot wheel maps the 24 keys to codes ``1A..12A`` (minor) and ``1B..12B``
(major). This module accepts the many notations found in Rekordbox/Serato/MIK
exports (e.g. ``Am``, ``A min``, ``8A``, ``F#m``, ``Gbm``, ``Abm``) and returns a
canonical Camelot code, or ``None`` when the key can't be understood.

No I/O — safe to unit-test in isolation.
"""
from __future__ import annotations

import re

# Canonical Camelot wheel. Each tuple is (camelot_code, set of accepted note names).
# Enharmonic equivalents share a code (e.g. C# == Db).
_MINOR = {
    "1A": {"abm", "g#m"},
    "2A": {"ebm", "d#m"},
    "3A": {"bbm", "a#m"},
    "4A": {"fm"},
    "5A": {"cm"},
    "6A": {"gm"},
    "7A": {"dm"},
    "8A": {"am"},
    "9A": {"em"},
    "10A": {"bm"},
    "11A": {"f#m", "gbm"},
    "12A": {"dbm", "c#m"},
}
_MAJOR = {
    "1B": {"b"},
    "2B": {"f#", "gb"},
    "3B": {"db", "c#"},
    "4B": {"ab", "g#"},
    "5B": {"eb", "d#"},
    "6B": {"bb", "a#"},
    "7B": {"f"},
    "8B": {"c"},
    "9B": {"g"},
    "10B": {"d"},
    "11B": {"a"},
    "12B": {"e"},
}

# Build reverse lookup: note-name -> camelot code.
_NOTE_TO_CAMELOT: dict[str, str] = {}
for _code, _names in {**_MINOR, **_MAJOR}.items():
    for _n in _names:
        _NOTE_TO_CAMELOT[_n] = _code

_VALID_CAMELOT = set(_MINOR) | set(_MAJOR)

_CAMELOT_RE = re.compile(r"^(1[0-2]|[1-9])([ab])$")


def normalize_key(raw: str | None) -> str | None:
    """Return the Camelot code for ``raw``, or ``None`` if unrecognized."""
    if not raw:
        return None
    s = raw.strip().lower()
    if not s:
        return None

    # Already a Camelot code? (e.g. "8a", "11B")
    m = _CAMELOT_RE.match(s)
    if m:
        return f"{m.group(1)}{m.group(2).upper()}"

    # Open Key notation (e.g. "1m", "1d") -> not handled here; fall through.

    # Normalize note-name notations. Collapse separators/spaces so that
    # "A min", "A-minor", "Amin", "F# Major" all reduce to a compact token.
    s = re.sub(r"[\s\-_]+", "", s)

    is_minor = False

    # Detect mode from a trailing suffix. Note names never end in 'm', so a
    # trailing 'm' unambiguously marks a minor key (e.g. "am", "f#m", "abm").
    for suffix in ("minor", "min", "maj", "major"):
        if s.endswith(suffix):
            is_minor = suffix.startswith("min")
            s = s[: -len(suffix)]
            break
    else:
        if s.endswith("m"):
            is_minor = True
            s = s[:-1]

    # Now ``s`` should be a bare note like "a", "f#", "gb", "ab".
    note = s
    if not note:
        return None

    if is_minor:
        return _NOTE_TO_CAMELOT.get(note + "m")
    # default to major when no mode marker
    return _NOTE_TO_CAMELOT.get(note)


def parse_camelot(code: str | None) -> tuple[int, str] | None:
    """Split a Camelot code into (number 1..12, letter 'A'|'B')."""
    if not code:
        return None
    m = _CAMELOT_RE.match(code.strip().lower())
    if not m:
        return None
    return int(m.group(1)), m.group(2).upper()


def is_valid_camelot(code: str | None) -> bool:
    return code in _VALID_CAMELOT
