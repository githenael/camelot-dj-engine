"""Parser for Rekordbox ``collection.xml`` exports (DJ_PLAYLISTS format)."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from urllib.parse import unquote

from app.services.parsers.base import (
    LibraryParser,
    ParsedPlaylist,
    ParsedTrack,
    ParseResult,
)


class RekordboxParser(LibraryParser):
    source = "rekordbox"

    def can_parse(self, raw: bytes, filename: str | None) -> bool:
        head = raw[:512].lstrip().lower()
        return b"dj_playlists" in head or b"<collection" in head

    def parse(self, raw: bytes, filename: str | None = None) -> ParseResult:
        result = ParseResult(name=filename or "Rekordbox import")
        try:
            root = ET.fromstring(raw)
        except ET.ParseError as exc:
            result.warnings.append(f"Invalid XML: {exc}")
            return result

        collection = root.find("COLLECTION")
        if collection is None:
            result.warnings.append("No <COLLECTION> element found.")
            return result

        for el in collection.findall("TRACK"):
            track = self._parse_track(el, result)
            if track is not None:
                result.tracks.append(track.finalize())

        self._parse_playlists(root, result)
        return result

    def _parse_track(self, el: ET.Element, result: ParseResult) -> ParsedTrack | None:
        title = el.get("Name")
        track_id = el.get("TrackID")
        if not title:
            result.warnings.append(f"Skipped track {track_id or '?'}: missing Name.")
            return None

        location = el.get("Location")
        file_path = unquote(location) if location else None

        return ParsedTrack(
            title=title,
            artist=el.get("Artist") or None,
            album=el.get("Album") or None,
            genre=el.get("Genre") or None,
            bpm=_to_float(el.get("AverageBpm")),
            musical_key=el.get("Tonality") or None,
            duration_seconds=_to_int(el.get("TotalTime")),
            year=_to_int(el.get("Year")),
            comment=el.get("Comments") or None,
            source_track_id=track_id,
            file_path=file_path,
        )

    def _parse_playlists(self, root: ET.Element, result: ParseResult) -> None:
        playlists_el = root.find("PLAYLISTS")
        if playlists_el is None:
            return
        # NODE Type="1" are actual playlists; Type="0" are folders.
        for node in playlists_el.iter("NODE"):
            if node.get("Type") != "1":
                continue
            name = node.get("Name") or "Playlist"
            ids = [t.get("Key") for t in node.findall("TRACK") if t.get("Key")]
            if ids:
                result.playlists.append(ParsedPlaylist(name=name, track_source_ids=ids))


def _to_float(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    try:
        f = float(value)
        return f if f > 0 else None
    except ValueError:
        return None


def _to_int(value: str | None) -> int | None:
    f = _to_float(value)
    return int(f) if f is not None else None
