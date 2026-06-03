"""Generate a Rekordbox-importable ``DJ_PLAYLISTS`` XML document.

Rekordbox imports this as an external collection (File -> Import -> rekordbox xml),
which is the standard, supported interchange path; it does not write back into
Rekordbox's own database. The generated XML round-trips through our own importer.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Sequence
from urllib.parse import quote

from app.models.track import Track


def build_rekordbox_xml(tracks: Sequence[Track], playlist_name: str = "Camelot Mix") -> bytes:
    root = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
    ET.SubElement(root, "PRODUCT", Name="Camelot", Version="0.1.0", Company="Camelot")

    collection = ET.SubElement(root, "COLLECTION", Entries=str(len(tracks)))
    for t in tracks:
        attrs = {"TrackID": str(t.id), "Name": t.title or ""}
        if t.artist:
            attrs["Artist"] = t.artist
        if t.album:
            attrs["Album"] = t.album
        if t.genre:
            attrs["Genre"] = t.genre
        if t.bpm is not None:
            attrs["AverageBpm"] = f"{float(t.bpm):.2f}"
        if t.musical_key:
            attrs["Tonality"] = t.musical_key
        if t.duration_seconds:
            attrs["TotalTime"] = str(t.duration_seconds)
        if t.year:
            attrs["Year"] = str(t.year)
        if t.comment:
            attrs["Comments"] = t.comment
        if t.file_path:
            attrs["Location"] = _to_location(t.file_path)
        ET.SubElement(collection, "TRACK", **attrs)

    playlists = ET.SubElement(root, "PLAYLISTS")
    root_node = ET.SubElement(playlists, "NODE", Type="0", Name="ROOT", Count="1")
    playlist = ET.SubElement(
        root_node,
        "NODE",
        Name=playlist_name,
        Type="1",
        KeyType="0",
        Entries=str(len(tracks)),
    )
    for t in tracks:
        ET.SubElement(playlist, "TRACK", Key=str(t.id))

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _to_location(path: str) -> str:
    # Rekordbox stores a file URI; preserve path separators when percent-encoding.
    prefix = "" if path.startswith("/") else "/"
    return "file://localhost" + quote(prefix + path)
