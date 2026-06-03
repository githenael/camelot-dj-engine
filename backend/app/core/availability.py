"""Track availability: is the underlying audio file actually present on disk?

Serato/Rekordbox libraries keep entries for files that may live on an
unplugged USB drive or that have been deleted. Those tracks should not be
suggested (you can't play what you don't have). This module answers "does this
path resolve right now?" with a short TTL cache so repeated checks (live
polling, large lists) stay cheap while still reflecting a drive being plugged
back in within a few seconds.

A track with *no* path is treated as available: we simply can't prove otherwise
(e.g. streaming/reference entries), so we don't hide it.
"""
from __future__ import annotations

import os
import time
from urllib.parse import unquote, urlparse

_TTL_SECONDS = 30.0
_cache: dict[str, tuple[float, bool]] = {}


def _to_fs_path(path: str) -> str:
    """Normalize a stored path to a filesystem path.

    Rekordbox exports store locations as ``file://localhost/Users/...`` URIs;
    Serato stores plain absolute paths. Convert URIs so existence checks work.
    """
    if path.startswith("file://"):
        return unquote(urlparse(path).path)
    return path


def _exists(path: str) -> bool:
    now = time.monotonic()
    hit = _cache.get(path)
    if hit is not None and now - hit[0] < _TTL_SECONDS:
        return hit[1]
    try:
        ok = os.path.exists(_to_fs_path(path))
    except OSError:
        ok = False
    _cache[path] = (now, ok)
    return ok


def is_available(file_path: str | None) -> bool:
    """True unless the track has a file path that does not resolve on disk."""
    if not file_path:
        return True
    return _exists(file_path)


def clear_cache() -> None:
    """Drop the existence cache (used by tests)."""
    _cache.clear()
