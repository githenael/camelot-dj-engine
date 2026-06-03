"""PyInstaller entrypoint: run the Camelot FastAPI backend as a desktop sidecar.

This module is bundled into a standalone binary (see ``camelot-sidecar.spec``)
that the Tauri shell launches on app startup and terminates on exit. It serves
the same FastAPI app (``app.main:app``) on a loopback port and uses the same
local-first ``~/.camelot`` data directory as the dev backend — nothing about the
domain changes, this is purely a different process entrypoint.

Configuration (all optional, sensible desktop defaults):
- ``CAMELOT_HOST``  loopback host to bind            (default ``127.0.0.1``)
- ``CAMELOT_PORT``  port the WebView talks to         (default ``8420``)
- ``CORS_ORIGINS``  allowed origins for the FastAPI CORS middleware. Defaulted
  here to the Tauri WebView origins plus the usual dev origins so the bundled
  UI (served from ``tauri://localhost``) can reach the API.
"""
from __future__ import annotations

import os

# Dedicated loopback port for the desktop build. Chosen to avoid colliding with
# the dev backend on :8000 so the app and the dev server can coexist.
DEFAULT_PORT = 8420
DEFAULT_HOST = "127.0.0.1"


def _configure_env() -> tuple[str, int]:
    host = os.environ.get("CAMELOT_HOST", DEFAULT_HOST)
    port = int(os.environ.get("CAMELOT_PORT", str(DEFAULT_PORT)))

    # The Tauri WebView serves the static frontend from tauri://localhost (macOS)
    # / http://tauri.localhost. Allow those plus dev origins. setdefault so an
    # explicit CORS_ORIGINS from the environment still wins.
    os.environ.setdefault(
        "CORS_ORIGINS",
        ",".join(
            [
                "tauri://localhost",
                "http://tauri.localhost",
                "http://localhost:3000",
                f"http://localhost:{port}",
                f"http://127.0.0.1:{port}",
            ]
        ),
    )
    return host, port


def main() -> None:
    host, port = _configure_env()

    # Imported after the environment is configured so Settings (which reads
    # CORS_ORIGINS) picks up the desktop defaults.
    import uvicorn

    from app.main import app

    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
