"""Parser for Serato libraries: CSV exports (and Mixed In Key style CSVs) plus
native binary files (``database V2`` and ``.crate``).

Serato/MIK CSVs vary in column naming, so we resolve columns by a set of
aliases rather than fixed positions. Binary files are delegated to
:mod:`app.services.parsers.serato_binary`.
"""
from __future__ import annotations

import csv
import io

from app.services.parsers.base import LibraryParser, ParsedTrack, ParseResult
from app.services.parsers.serato_binary import (
    is_serato_binary,
    parse_serato_crate,
    parse_serato_database,
)

# Map canonical field -> accepted header names (lowercased).
_ALIASES: dict[str, tuple[str, ...]] = {
    "title": ("name", "title", "song", "track"),
    "artist": ("artist", "artists"),
    "album": ("album",),
    "genre": ("genre",),
    "bpm": ("bpm", "tempo"),
    "musical_key": ("key", "tonality", "musical key"),
    "energy": ("energy",),
    "duration_seconds": ("length", "time", "duration"),
    "year": ("year",),
    "comment": ("comment", "comments", "comment 2"),
    "source_track_id": ("id", "track id", "file id"),
    "file_path": ("location", "filename", "file", "path"),
}


class SeratoParser(LibraryParser):
    source = "serato"

    def can_parse(self, raw: bytes, filename: str | None) -> bool:
        if is_serato_binary(raw):
            return True
        if filename and filename.lower().endswith((".csv", ".crate")):
            return True
        head = raw[:512].lstrip().lower()
        # Heuristic: comma-separated header containing typical columns, not XML.
        if head.startswith(b"<"):
            return False
        return b"," in head and (b"name" in head or b"artist" in head or b"bpm" in head)

    def parse(self, raw: bytes, filename: str | None = None) -> ParseResult:
        if is_serato_binary(raw):
            return self._parse_binary(raw, filename)
        return self._parse_csv(raw, filename)

    def _parse_binary(self, raw: bytes, filename: str | None) -> ParseResult:
        result = ParseResult(name=filename or "Serato import")
        tracks = parse_serato_database(raw)
        if tracks:
            result.tracks = tracks
            return result
        # No database tracks -> this is likely a standalone .crate (paths only),
        # which lacks the metadata needed to recommend transitions.
        paths = parse_serato_crate(raw)
        if paths:
            result.warnings.append(
                f"This Serato crate references {len(paths)} tracks but has no "
                "metadata. Import the Serato 'database V2' file for BPM/key/genre."
            )
        else:
            result.warnings.append("Unrecognized Serato binary file.")
        return result

    def _parse_csv(self, raw: bytes, filename: str | None = None) -> ParseResult:
        result = ParseResult(name=filename or "Serato import")
        text = raw.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        if reader.fieldnames is None:
            result.warnings.append("Empty or headerless CSV.")
            return result

        colmap = self._resolve_columns(reader.fieldnames)
        if "title" not in colmap:
            result.warnings.append("Could not find a title/name column.")
            return result

        for i, row in enumerate(reader, start=1):
            track = self._parse_row(row, colmap, i, result)
            if track is not None:
                result.tracks.append(track.finalize())
        return result

    def _resolve_columns(self, headers: list[str]) -> dict[str, str]:
        lookup = {h.strip().lower(): h for h in headers}
        resolved: dict[str, str] = {}
        for field, aliases in _ALIASES.items():
            for alias in aliases:
                if alias in lookup:
                    resolved[field] = lookup[alias]
                    break
        return resolved

    def _parse_row(
        self, row: dict[str, str], colmap: dict[str, str], idx: int, result: ParseResult
    ) -> ParsedTrack | None:
        def val(field: str) -> str | None:
            col = colmap.get(field)
            if not col:
                return None
            v = (row.get(col) or "").strip()
            return v or None

        title = val("title")
        if not title:
            result.warnings.append(f"Skipped row {idx}: missing title.")
            return None

        return ParsedTrack(
            title=title,
            artist=val("artist"),
            album=val("album"),
            genre=val("genre"),
            bpm=_to_float(val("bpm")),
            musical_key=val("musical_key"),
            energy=_to_int(val("energy")),
            duration_seconds=_parse_duration(val("duration_seconds")),
            year=_to_int(val("year")),
            comment=val("comment"),
            source_track_id=val("source_track_id") or f"row-{idx}",
            file_path=val("file_path"),
        )


def _to_float(value: str | None) -> float | None:
    if not value:
        return None
    try:
        f = float(value.replace(",", "."))
        return f if f > 0 else None
    except ValueError:
        return None


def _to_int(value: str | None) -> int | None:
    f = _to_float(value)
    return int(f) if f is not None else None


def _parse_duration(value: str | None) -> int | None:
    """Accepts seconds ("215") or "mm:ss" / "hh:mm:ss"."""
    if not value:
        return None
    if ":" in value:
        parts = value.split(":")
        try:
            nums = [int(p) for p in parts]
        except ValueError:
            return None
        seconds = 0
        for n in nums:
            seconds = seconds * 60 + n
        return seconds
    return _to_int(value)
