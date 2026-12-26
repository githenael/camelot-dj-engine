"""SQLAlchemy ORM models for the DJ library domain."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Library(Base):
    __tablename__ = "libraries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)  # rekordbox|serato
    # Who the library belongs to. Always "local" on a single-user install; a
    # random per-browser id on the hosted version.
    workspace: Mapped[str] = mapped_column(
        String(64), nullable=False, default="local", server_default="local", index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    tracks: Mapped[list[Track]] = relationship(
        back_populates="library", cascade="all, delete-orphan"
    )
    playlists: Mapped[list[Playlist]] = relationship(
        back_populates="library", cascade="all, delete-orphan"
    )


class Track(Base):
    __tablename__ = "tracks"
    __table_args__ = (
        UniqueConstraint("library_id", "source_track_id", name="uq_track_source"),
        Index("ix_tracks_library_id", "library_id"),
        Index("ix_tracks_bpm", "bpm"),
        Index("ix_tracks_camelot", "camelot"),
        Index("ix_tracks_genre", "genre"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    library_id: Mapped[int] = mapped_column(
        ForeignKey("libraries.id", ondelete="CASCADE"), nullable=False
    )

    title: Mapped[str] = mapped_column(String(512), nullable=False)
    artist: Mapped[str | None] = mapped_column(String(512))
    album: Mapped[str | None] = mapped_column(String(512))
    genre: Mapped[str | None] = mapped_column(String(128))

    bpm: Mapped[float | None] = mapped_column(Numeric(6, 2))
    musical_key: Mapped[str | None] = mapped_column(String(32))  # raw as exported
    camelot: Mapped[str | None] = mapped_column(String(4))  # normalized, e.g. "8A"
    energy: Mapped[int | None] = mapped_column(SmallInteger)  # 1..10

    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    year: Mapped[int | None] = mapped_column(Integer)
    comment: Mapped[str | None] = mapped_column(String(2048))
    source_track_id: Mapped[str | None] = mapped_column(String(128))
    file_path: Mapped[str | None] = mapped_column(String(1024))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    library: Mapped[Library] = relationship(back_populates="tracks")


class Playlist(Base):
    __tablename__ = "playlists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    library_id: Mapped[int] = mapped_column(
        ForeignKey("libraries.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    library: Mapped[Library] = relationship(back_populates="playlists")
    entries: Mapped[list[PlaylistTrack]] = relationship(
        back_populates="playlist", cascade="all, delete-orphan"
    )


class PlaylistTrack(Base):
    __tablename__ = "playlist_tracks"

    playlist_id: Mapped[int] = mapped_column(
        ForeignKey("playlists.id", ondelete="CASCADE"), primary_key=True
    )
    track_id: Mapped[int] = mapped_column(
        ForeignKey("tracks.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0)

    playlist: Mapped[Playlist] = relationship(back_populates="entries")
