"""Data-access layer. The only place that composes queries against the ORM."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.track import Library, Track


def _lower(col):  # type: ignore[no-untyped-def]
    """Case-insensitive, null-safe column for LIKE searches."""
    return func.lower(func.coalesce(col, ""))


class TrackRepository:
    def __init__(self, db: Session):
        self.db = db

    # ----- libraries ------------------------------------------------------
    def create_library(self, name: str, source: str) -> Library:
        library = Library(name=name, source=source)
        self.db.add(library)
        self.db.flush()  # populate id without committing
        return library

    def list_libraries(self) -> list[Library]:
        return list(self.db.scalars(select(Library).order_by(Library.created_at.desc())))

    def get_library_or_none(self, library_id: int) -> Library | None:
        return self.db.get(Library, library_id)

    def track_counts_by_library(self) -> dict[int, int]:
        rows = self.db.execute(
            select(Track.library_id, func.count()).group_by(Track.library_id)
        ).all()
        return {lib_id: n for lib_id, n in rows}

    def delete_library(self, library_id: int) -> bool:
        """Delete a library and (via cascade) its tracks/playlists. False if absent."""
        library = self.db.get(Library, library_id)
        if library is None:
            return False
        self.db.delete(library)
        self.db.flush()
        return True

    # ----- tracks ---------------------------------------------------------
    def add_tracks(self, tracks: list[Track]) -> None:
        self.db.add_all(tracks)

    def get(self, track_id: int) -> Track | None:
        return self.db.get(Track, track_id)

    def list_tracks(
        self,
        *,
        library_id: int | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Track]:
        stmt = select(Track)
        if library_id is not None:
            stmt = stmt.where(Track.library_id == library_id)
        if search:
            like = f"%{search.lower()}%"
            stmt = stmt.where(
                _lower(Track.title).like(like) | _lower(Track.artist).like(like)
            )
        stmt = stmt.order_by(Track.artist, Track.title).limit(limit).offset(offset)
        return list(self.db.scalars(stmt))

    def get_many(self, track_ids: list[int]) -> dict[int, Track]:
        if not track_ids:
            return {}
        rows = self.db.scalars(select(Track).where(Track.id.in_(track_ids)))
        return {t.id: t for t in rows}

    def library_version(self, library_id: int) -> tuple[str, int, int]:
        """Cheap change stamp: (library created_at, track count, highest track id).

        Tracks are only added by imports or removed with their library, so the
        count and max id change whenever the contents do. created_at guards
        against SQLite reusing ids after a library is deleted and re-imported.
        """
        library = self.db.get(Library, library_id)
        created = library.created_at.isoformat() if library and library.created_at else ""
        count, max_id = self.db.execute(
            select(func.count(Track.id), func.coalesce(func.max(Track.id), 0)).where(
                Track.library_id == library_id
            )
        ).one()
        return created, int(count), int(max_id)

    def library_tracks(self, library_id: int) -> list[Track]:
        """Every track in a library (no cap), for building the candidate index."""
        return list(self.db.scalars(select(Track).where(Track.library_id == library_id)))

    def candidate_pool(self, seed: Track, *, max_candidates: int = 500) -> list[Track]:
        """Tracks eligible to follow the seed (same library, excluding itself)."""
        stmt = (
            select(Track)
            .where(Track.library_id == seed.library_id, Track.id != seed.id)
            .limit(max_candidates)
        )
        return list(self.db.scalars(stmt))
