"""Ingestion use-case: pick a parser, normalize, persist a library + tracks."""
from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from app.models.track import Playlist, PlaylistTrack, Track
from app.repositories.track_repository import TrackRepository
from app.services.parsers import (
    LibraryParser,
    ParseResult,
    RekordboxParser,
    SeratoParser,
)
from app.services.serato_library import read_serato_folder


class UnsupportedFormatError(ValueError):
    pass


class IngestionService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TrackRepository(db)
        self._parsers: list[LibraryParser] = [RekordboxParser(), SeratoParser()]

    def _select_parser(
        self, raw: bytes, filename: str | None, source: str | None
    ) -> LibraryParser:
        if source:
            for p in self._parsers:
                if p.source == source:
                    return p
            raise UnsupportedFormatError(f"Unknown source '{source}'.")
        for p in self._parsers:
            if p.can_parse(raw, filename):
                return p
        raise UnsupportedFormatError(
            "Could not detect library format. Pass source=rekordbox or source=serato."
        )

    def import_library(
        self,
        raw: bytes,
        *,
        filename: str | None = None,
        source: str | None = None,
        name: str | None = None,
    ) -> tuple[int, ParseResult]:
        """Parse + persist uploaded bytes. Returns (library_id, parse_result)."""
        parser = self._select_parser(raw, filename, source)
        parsed = parser.parse(raw, filename)
        return self._persist(parser.source, parsed, name)

    def import_local_path(
        self,
        path: str,
        *,
        source: str | None = None,
        name: str | None = None,
    ) -> tuple[int, ParseResult]:
        """Import from a filesystem path on the machine running the backend.

        Accepts a Rekordbox XML / Serato CSV / Serato binary file, or a folder
        containing a ``_Serato_`` directory (full database + crates).
        """
        p = Path(path).expanduser()
        if not p.exists():
            raise UnsupportedFormatError(f"Path not found: {path}")

        if p.is_dir():
            try:
                parsed = read_serato_folder(p)
            except FileNotFoundError as exc:
                raise UnsupportedFormatError(str(exc)) from exc
            return self._persist("serato", parsed, name)

        raw = p.read_bytes()
        parser = self._select_parser(raw, p.name, source)
        parsed = parser.parse(raw, p.name)
        return self._persist(parser.source, parsed, name)

    def _persist(
        self, source: str, parsed: ParseResult, name: str | None
    ) -> tuple[int, ParseResult]:
        library = self.repo.create_library(name=name or parsed.name, source=source)

        # Persist tracks and keep a map from source id -> ORM track for playlists.
        by_source: dict[str, Track] = {}
        orm_tracks: list[Track] = []
        for pt in parsed.tracks:
            track = Track(
                library_id=library.id,
                title=pt.title,
                artist=pt.artist,
                album=pt.album,
                genre=pt.genre,
                bpm=pt.bpm,
                musical_key=pt.musical_key,
                camelot=pt.camelot,
                energy=pt.energy,
                duration_seconds=pt.duration_seconds,
                year=pt.year,
                comment=pt.comment,
                source_track_id=pt.source_track_id,
                file_path=pt.file_path,
            )
            orm_tracks.append(track)
            if pt.source_track_id:
                by_source[pt.source_track_id] = track

        self.repo.add_tracks(orm_tracks)
        self.db.flush()  # assign track ids before wiring playlists

        self._persist_playlists(parsed, library.id, by_source)
        return library.id, parsed

    def _persist_playlists(
        self, parsed: ParseResult, library_id: int, by_source: dict[str, Track]
    ) -> None:
        for pp in parsed.playlists:
            members = [by_source[sid] for sid in pp.track_source_ids if sid in by_source]
            if not members:
                continue
            playlist = Playlist(library_id=library_id, name=pp.name)
            self.db.add(playlist)
            self.db.flush()
            for position, track in enumerate(members):
                self.db.add(
                    PlaylistTrack(
                        playlist_id=playlist.id, track_id=track.id, position=position
                    )
                )
