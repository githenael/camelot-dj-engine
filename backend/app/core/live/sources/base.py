"""The contract every live source implements: ``poll() -> LiveSnapshot``."""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.core.live.state import LiveSnapshot


class LiveSource(ABC):
    name: str = "unknown"

    @abstractmethod
    def poll(self) -> LiveSnapshot:
        """Return the current deck state. Must be cheap and side-effect free;
        the session service calls this on every client poll (~every 2s)."""
        raise NotImplementedError
