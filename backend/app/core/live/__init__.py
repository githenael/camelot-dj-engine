"""Live deck-awareness core: a pluggable source model for "what's playing"."""
from __future__ import annotations

from app.core.live.sources.base import LiveSource
from app.core.live.sources.now_playing_file import (
    NowPlayingFileSource,
    parse_now_playing,
)
from app.core.live.sources.pushed import PushedSource
from app.core.live.sources.serato_history import (
    SeratoHistorySource,
    current_decks,
    parse_session,
)
from app.core.live.sources.simulator import SimulatorSource, build_sequence
from app.core.live.state import DeckSignal, LiveSnapshot

__all__ = [
    "DeckSignal",
    "LiveSnapshot",
    "LiveSource",
    "SimulatorSource",
    "build_sequence",
    "NowPlayingFileSource",
    "parse_now_playing",
    "PushedSource",
    "SeratoHistorySource",
    "parse_session",
    "current_decks",
]
