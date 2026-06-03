# Desktop packaging (Camelot.app)

Goal: ship Camelot as a **double-click desktop app** — no manual `localhost`,
no `uvicorn`, no `npm run dev`. The app opens a native window, starts the
backend for you, and shuts it down on quit.

## Architecture

```
┌──────────────────────────── Camelot.app (Tauri) ───────────────────────────┐
│                                                                             │
│  Native window (system WebView)            Rust shell (desktop/src-tauri)   │
│  └─ static Next.js export (embedded)       ├─ spawns the sidecar on startup │
│       fetches  ─────────────────────────►  └─ kills the sidecar on exit     │
│       http://127.0.0.1:8420                                                 │
│                                            spawns ▼                         │
│                                   camelot-server  (PyInstaller binary)      │
│                                   = FastAPI + uvicorn on 127.0.0.1:8420     │
│                                   data: ~/.camelot/camelot.db (SQLite)      │
└─────────────────────────────────────────────────────────────────────────────┘
```

- **Shell:** [Tauri v2](https://v2.tauri.app/) — system WebView + a small Rust
  binary (no bundled Chromium). Chosen over Electron for footprint; see
  `DECISIONS.md`.
- **Frontend:** Next.js **static export** (`output: 'export'`), enabled only when
  `NEXT_OUTPUT_EXPORT=true` so the normal dev/Docker flows are unaffected. The
  export is written to a dedicated `frontend/.next-desktop` dir (via `distDir`)
  so it never clobbers a running `next dev` server's `.next` cache; Tauri embeds
  it into the app binary at compile time. The API base URL is baked in at export
  time via `NEXT_PUBLIC_API_URL` (default `http://127.0.0.1:8420`).
- **Backend:** the existing `app.main:app` packaged by **PyInstaller** into a
  standalone `camelot-server` binary, launched by Tauri as a
  [sidecar](https://v2.tauri.app/develop/sidecar/). Same `~/.camelot` data dir as
  dev. Entrypoint: `backend/desktop_sidecar.py`.
- **Port:** `8420` (loopback). Dedicated so the packaged app and the dev backend
  (`:8000`) can run side by side. Override with `CAMELOT_PORT` (must match the
  frontend export's `NEXT_PUBLIC_API_URL` and `SIDECAR_PORT` in `src/main.rs`).

## Layout

```
desktop/
  package.json                 # @tauri-apps/cli + scripts (dev/build/frontend:export)
  src-tauri/
    Cargo.toml                 # Rust deps (tauri, tauri-plugin-shell)
    build.rs
    tauri.conf.json            # window, bundle, externalBin (sidecar), frontendDist
    capabilities/default.json  # permission to spawn the camelot-server sidecar
    src/main.rs                # spawn sidecar on setup, kill on exit
    icons/                     # placeholder icons (regenerate with `tauri icon`)
    binaries/                  # camelot-server-<triple> lands here (gitignored)
backend/
  desktop_sidecar.py           # PyInstaller entrypoint (uvicorn + env defaults)
  camelot-sidecar.spec         # PyInstaller build spec
  scripts/build_sidecar.sh     # build + rename to target-triple + copy to desktop
Makefile                       # convenience targets
```

## Prerequisites

| Tool | Version | Install |
| --- | --- | --- |
| Node | 20+ | already present |
| Rust + cargo | stable (1.77.2+) | `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \| sh` |
| Tauri CLI | v2 | `make desktop-install` (adds `@tauri-apps/cli` to `desktop/`) |
| PyInstaller | 6.11.1 | installed into `backend/.venv` by `build_sidecar.sh` |
| Xcode CLT | — | `xcode-select --install` (provides `clang`, the linker) — already present |

macOS only for the steps below (the same shape works on Windows/Linux with
different target triples and bundle targets).

## Build & run

### 1. Build the backend sidecar (PyInstaller)

```bash
make sidecar
# → desktop/src-tauri/binaries/camelot-server-aarch64-apple-darwin
```

Smoke-test the bundled binary directly:

```bash
CAMELOT_PORT=8420 desktop/src-tauri/binaries/camelot-server-aarch64-apple-darwin &
curl -s http://127.0.0.1:8420/health     # → {"status":"ok"}
kill %1
```

### 2. Run the app in dev

```bash
make desktop-dev        # builds sidecar, then `tauri dev`
# (tauri dev runs `frontend:export` itself via beforeDevCommand)
```

This opens the **Camelot** window with the backend running behind it: import a
library, get recommendations, plan a set — all without touching a terminal.

> The export goes to `frontend/.next-desktop` (its own `distDir`), so it does
> **not** touch a running `next dev` server's `.next` cache — the two coexist.

### 3. Build a distributable bundle (bonus)

```bash
make desktop-build      # builds sidecar, then `tauri build`
# → desktop/src-tauri/target/release/bundle/{macos/Camelot.app, dmg/Camelot_0.1.0_aarch64.dmg}
```

### Icons

`desktop/src-tauri/icons/` ships a generated set (`32x32`, `64x64`, `128x128`,
`128x128@2x`, `icon.icns`, `icon.ico`, `icon.png`) derived from a placeholder
mark. Replace with real artwork before shipping:

```bash
cd desktop && npm run tauri icon path/to/camelot-logo.png
# regenerates the PNG set + icon.icns + icon.ico (referenced by bundle.icon)
```

## Known gaps / TODO

- **Code signing & notarization (not done).** `tauri build` produces an
  *unsigned* `.app`/`.dmg`; macOS Gatekeeper will warn ("unidentified
  developer") and notarized distribution is required for sharing. To sign:
  - Apple Developer ID Application cert in the keychain.
  - Tauri v2 macOS signing env: `APPLE_CERTIFICATE`, `APPLE_CERTIFICATE_PASSWORD`,
    `APPLE_SIGNING_IDENTITY`, and for notarization `APPLE_ID`,
    `APPLE_PASSWORD` (app-specific), `APPLE_TEAM_ID`.
  - See https://v2.tauri.app/distribute/sign/macos/ and `.../distribute/macos-application-distribution/`.
- **Auto-update** not wired. Tauri's updater plugin + a signed release feed
  (`tauri-plugin-updater`) is the path; out of scope here.
- **Universal binary.** The sidecar + Rust build target the host arch only
  (`aarch64-apple-darwin` here). For a universal app, build the sidecar for both
  `aarch64`/`x86_64` and use `tauri build --target universal-apple-darwin`.
- **Bundle size.** ~23 MB `.app` / ~21 MB `.dmg` (the onefile PyInstaller sidecar
  is ~20 MB compressed). The spec excludes `tkinter`/`psycopg` (desktop is
  SQLite-only) to keep it lean.

## Build status (verified 2026-06-03)

Built and verified end-to-end on macOS 15 (Apple Silicon, `aarch64-apple-darwin`):

- **Toolchain:** Rust 1.96.0 (rustup), Tauri CLI v2 (`@tauri-apps/cli`),
  PyInstaller 6.11.1 all installed cleanly.
- **Sidecar:** `make sidecar` produced `camelot-server-aarch64-apple-darwin`
  (~20 MB); run directly it serves `GET /health → {"status":"ok"}`.
- **Bundle:** `tauri build` produced:
  - `desktop/src-tauri/target/release/bundle/macos/Camelot.app` (~23 MB)
  - `desktop/src-tauri/target/release/bundle/dmg/Camelot_0.1.0_aarch64.dmg` (~21 MB)
- **End-to-end:** launching `Camelot.app` auto-spawns the sidecar; the WebView's
  origin reaches it on `127.0.0.1:8420` — `/health` and `/api/v1/libraries`
  (real `~/.camelot` data) both return 200. Quitting the app shuts the sidecar
  down and releases the port.
- Backend tests green (`pytest`, ruff) — only additive sidecar code was added.

**Only remaining gap: the bundle is unsigned/un-notarized** (see Code signing
above). Gatekeeper will warn on first open; right-click → Open, or sign with a
Developer ID, to distribute.

## Troubleshooting: “Go live” disabled in Camelot.app

The Live assistant enables **Go live** when Camelot knows at least one library
(from `GET /api/v1/libraries`), not only when track rows are loaded. The UI also
retries API calls for a few seconds while the PyInstaller sidecar starts.

If the button stays disabled (stop-sign cursor):

1. Confirm the sidecar is up: `curl -s http://127.0.0.1:8420/health` →
   `{"status":"ok"}` (or check Console.app / stderr for `[camelot-server]` logs).
2. Confirm libraries exist: `curl -s http://127.0.0.1:8420/api/v1/libraries`.
3. Rebuild the static export after frontend changes:
   `make frontend-export` then `make desktop-build`.
4. CORS: the WebView origin is `tauri://localhost`; the sidecar and default
   backend settings must allow it (see `backend/desktop_sidecar.py` and
   `app/core/config.py`).
