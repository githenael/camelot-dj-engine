"""A universal "now playing" source backed by a JSON file.

This is the integration contract: any bridge (a Serato history watcher, a
Rekordbox Pro DJ Link listener, an OBS/streaming tool, a manual script) writes
the currently-playing decks to a small JSON file, and Camelot mirrors it. This
keeps Camelot decoupled from any single vendor protocol while still being a real,
local-first sync. Expected shape::

    {
      "source": "serato",
      "decks": [
        {"deck": 1, "title": "...", "artist": "...", "bpm": 124.0,
         "key": "8A", "playing": true},
        {"deck": 2, "title": "...", "artist": "...", "playing": false}
      ]
    }
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.live.sources.base import LiveSource
from app.core.live.state import DeckSignal, LiveSnapshot


def _as_float(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def parse_now_playing(data: dict[str, Any]) -> LiveSnapshot:
    """Pure parse of the now-playing contract into a snapshot."""
    source = str(data.get("source") or "file")
    decks: list[DeckSignal] = []
    raw_decks = data.get("decks")
    if isinstance(raw_decks, list):
        for i, item in enumerate(raw_decks):
            if not isinstance(item, dict):
                continue
            decks.append(
                DeckSignal(
                    deck=_as_int(item.get("deck")) or (i + 1),
                    title=(str(item["title"]) if item.get("title") else None),
                    artist=(str(item["artist"]) if item.get("artist") else None),
                    bpm=_as_float(item.get("bpm")),
                    key=(str(item["key"]) if item.get("key") else None),
                    playing=bool(item.get("playing", True)),
                    track_id=_as_int(item.get("track_id")),
                    path=(str(item["path"]) if item.get("path") else None),
                    started_at=_as_int(item.get("started_at")),
                )
            )
    return LiveSnapshot(source=source, decks=decks)


class NowPlayingFileSource(LiveSource):
    name = "file"

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def poll(self) -> LiveSnapshot:
        try:
            raw = self.path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, ValueError):
            return LiveSnapshot(source=self.name, decks=[])
        if not isinstance(data, dict):
            return LiveSnapshot(source=self.name, decks=[])
        snap = parse_now_playing(data)
        # preserve the configured source label if the file omitted one
        return snap
