"""Track availability: can we *positively confirm* the audio file is gone?

Serato/Rekordbox libraries keep entries for files that may live on an unplugged
USB/Thunderbolt drive or that have been deleted. We only want to hide tracks we
can prove are missing — not tracks that merely live on a drive that happens to
be unplugged right now (the user plugs it back in when they play).

The rule: a track is UNAVAILABLE only when its file resolves to a path on a
volume that is currently mounted, yet the file itself does not exist. If the
file is on an external volume (``/Volumes/<Name>/...``) and that volume is not
currently mounted (the ``/Volumes/<Name>`` directory is absent), we treat the
track as AVAILABLE — the drive is just unplugged. The macOS boot volume is
``/`` (paths not under ``/Volumes/...``); genuinely-missing files there are
still hidden. A track with *no* path is always available.

A short TTL cache keeps repeated checks (live polling, large lists) cheap while
still reflecting a drive being plugged back in within a few seconds.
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


def _on_unmounted_external_volume(fs_path: str) -> bool:
    """True when ``fs_path`` lives on a ``/Volumes/<Name>`` that isn't mounted.

    External drives mount under ``/Volumes/<Name>``; when the drive is unplugged
    that directory disappears. We can't confirm the file is gone in that case —
    the whole volume is simply absent — so the track should be kept.
    """
    prefix = "/Volumes/"
    if not fs_path.startswith(prefix):
        return False
    rest = fs_path[len(prefix):]
    name = rest.split("/", 1)[0]
    if not name:
        return False
    return not _exists(f"{prefix}{name}")


def is_available(file_path: str | None) -> bool:
    """True unless we can positively confirm the file is missing.

    Missing means: the file does not exist, *and* it does not sit on an external
    volume that is currently unmounted. Tracks with no path stay available.
    """
    if not file_path:
        return True
    # Imported lazily so tests and callers can toggle the setting via env.
    from app.core.config import get_settings

    settings = get_settings()
    # A hosted server never holds the visitor's music, so it can't judge.
    if settings.hosted or not settings.check_file_availability:
        return True
    if _exists(file_path):
        return True
    fs = _to_fs_path(file_path)
    if _on_unmounted_external_volume(fs):
        return True
    return False


def clear_cache() -> None:
    """Drop the existence/mount cache (used by tests)."""
    _cache.clear()
