"""Shared export types."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ExportFormat(StrEnum):
    REKORDBOX = "rekordbox"
    SERATO = "serato"


@dataclass(frozen=True)
class ExportResult:
    filename: str
    media_type: str
    content: bytes
