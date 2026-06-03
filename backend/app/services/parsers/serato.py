"""Parser for Serato CSV exports (and Mixed In Key style CSVs).

Serato/MIK CSVs vary in column naming, so we resolve columns by a set of
aliases rather than fixed positions.
"""
from __future__ import annotations

import csv
import io

from app.services.parsers.base import LibraryParser, ParsedTrack, ParseResult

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
        if filename and filename.lower().endswith(".csv"):
            return True
        head = raw[:512].lstrip().lower()
        # Heuristic: comma-separated header containing typical columns, not XML.
        if head.startswith(b"<"):
            return False
        return b"," in head and (b"name" in head or b"artist" in head or b"bpm" in head)

    def parse(self, raw: bytes, filename: str | None = None) -> ParseResult:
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
