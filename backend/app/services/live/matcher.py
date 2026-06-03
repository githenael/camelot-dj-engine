"""Resolve a reported :class:`DeckSignal` to a stored library ``Track``.

Sources report identity (title/artist/bpm/key) or an explicit ``track_id``. The
matcher normalizes title/artist and resolves against one library, using bpm/key
to break ties between same-named tracks.
"""
from __future__ import annotations

import re

from app.core.live.state import DeckSignal
from app.models.track import Track

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def _norm(value: str | None) -> str:
    if not value:
        return ""
    return _NON_ALNUM.sub(" ", value.lower()).strip()


def _basename(path: str | None) -> str:
    if not path:
        return ""
    return path.replace("\\", "/").rstrip("/").split("/")[-1].lower()


class TrackMatcher:
    def __init__(self, tracks: list[Track]):
        self._by_id: dict[int, Track] = {}
        self._by_title_artist: dict[str, list[Track]] = {}
        self._by_title: dict[str, list[Track]] = {}
        self._by_path: dict[str, Track] = {}
        self._by_basename: dict[str, list[Track]] = {}
        for t in tracks:
            self._by_id[t.id] = t
            self._by_title.setdefault(_norm(t.title), []).append(t)
            key = f"{_norm(t.title)}|{_norm(t.artist)}"
            self._by_title_artist.setdefault(key, []).append(t)
            for p in (t.file_path, t.source_track_id):
                if p:
                    self._by_path[p.lstrip("/")] = t
                    self._by_basename.setdefault(_basename(p), []).append(t)

    def match(self, signal: DeckSignal) -> Track | None:
        if signal.track_id is not None and signal.track_id in self._by_id:
            return self._by_id[signal.track_id]

        # File path is the most reliable signal when a source reports it.
        if signal.path:
            exact = self._by_path.get(signal.path.lstrip("/"))
            if exact is not None:
                return exact
            base = self._by_basename.get(_basename(signal.path))
            if base:
                return base[0] if len(base) == 1 else min(
                    base, key=lambda t: self._distance(t, signal)
                )

        if not signal.title:
            return None
        title = _norm(signal.title)
        ta = f"{title}|{_norm(signal.artist)}"
        candidates = self._by_title_artist.get(ta) or self._by_title.get(title)
        if not candidates:
            return None
        if len(candidates) == 1:
            return candidates[0]
        return min(candidates, key=lambda t: self._distance(t, signal))

    @staticmethod
    def _distance(track: Track, signal: DeckSignal) -> float:
        score = 0.0
        if signal.bpm is not None and track.bpm is not None:
            score += abs(float(track.bpm) - signal.bpm)
        if signal.key and track.camelot and signal.key.upper() != track.camelot.upper():
            score += 5.0
        return score
