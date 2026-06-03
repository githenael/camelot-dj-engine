"""Read a Serato library straight from a local ``_Serato_`` folder.

Combines the ``database V2`` catalog (full metadata) with the ordered
``Subcrates/*.crate`` files (playlist membership) into a single ParseResult.
This is the local-first path used by desktop / on-machine imports.
"""
from __future__ import annotations

from pathlib import Path

from app.services.parsers.base import ParsedPlaylist, ParseResult
from app.services.parsers.serato_binary import parse_serato_crate, parse_serato_database


def read_serato_folder(folder: str | Path) -> ParseResult:
    serato_dir = _find_serato_dir(Path(folder).expanduser())
    if serato_dir is None:
        raise FileNotFoundError(
            "Could not find a '_Serato_' folder at or under the given path."
        )

    result = ParseResult(name=f"Serato ({serato_dir.parent.name})")

    db_file = serato_dir / "database V2"
    if db_file.exists():
        result.tracks = parse_serato_database(db_file.read_bytes())
    else:
        result.warnings.append("No 'database V2' found; tracks may be incomplete.")

    subcrates = serato_dir / "Subcrates"
    if subcrates.is_dir():
        for crate in sorted(subcrates.glob("*.crate")):
            paths = parse_serato_crate(crate.read_bytes())
            if paths:
                result.playlists.append(
                    ParsedPlaylist(name=crate.stem, track_source_ids=paths)
                )
    return result


def _find_serato_dir(folder: Path) -> Path | None:
    if folder.name == "_Serato_" and folder.is_dir():
        return folder
    candidate = folder / "_Serato_"
    return candidate if candidate.is_dir() else None
