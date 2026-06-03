"""Generate a Serato ``.crate`` from tracks.

Drop the resulting file into ``<music>/_Serato_/Subcrates/`` and Serato shows it
as a crate on next launch. Crates reference tracks by file path, so only tracks
with a known ``file_path`` are included.
"""
from __future__ import annotations

from collections.abc import Sequence

from app.models.track import Track
from app.services.parsers.serato_binary import build_serato_crate


def build_serato_crate_export(tracks: Sequence[Track]) -> bytes:
    paths = [t.file_path for t in tracks if t.file_path]
    return build_serato_crate(paths)


def count_exportable(tracks: Sequence[Track]) -> int:
    return sum(1 for t in tracks if t.file_path)
