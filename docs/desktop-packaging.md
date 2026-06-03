# Desktop packaging (Camelot.app)

Goal: ship Camelot as a **double-click desktop app** — no manual `localhost`,
no `uvicorn`, no `npm run dev`. The app opens a native window, starts the
backend for you, and shuts it down on quit.

## Architecture

```
┌──────────────────────────── Camelot.app (Tauri) ───────────────────────────┐
│                                                                             │
│  Native window (system WebView)            Rust shell (desktop/src-tauri)   │
│  └─ static Next.js export (frontend/out)   ├─ spawns the sidecar on startup │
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
- **Frontend:** Next.js **static export** (`output: 'export'` → `frontend/out`),
  enabled only when `NEXT_OUTPUT_EXPORT=true` so the normal dev/Docker flows are
  unaffected. The API base URL is baked in at export time via
  `NEXT_PUBLIC_API_URL` (default `http://127.0.0.1:8420`).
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

> ⚠️ Stop any running `next dev` before an export build. A `next build` against
> a live dev server's `.next` corrupts its cache. `make desktop-dev` exports to
> `frontend/out`; if a dev server is up on the same `.next`, stop it first.

### 3. Build a distributable bundle (bonus)

```bash
make desktop-build      # builds sidecar, then `tauri build`
# → desktop/src-tauri/target/release/bundle/{macos/Camelot.app, dmg/Camelot_0.1.0_aarch64.dmg}
```

### Icons

`desktop/src-tauri/icons/` ships placeholder PNGs so dev runs. Replace them with
real artwork before shipping:

```bash
cd desktop && npm run tauri icon path/to/camelot-logo.png
# regenerates 32/128/128@2x PNGs + icon.icns + icon.ico
```

Then add `icons/icon.icns` to the `bundle.icon` array in `tauri.conf.json` (it's
required for the macOS `.app`/`.dmg`).

## Known gaps / TODO

- **Code signing & notarization (not done).** `tauri build` produces an
  *unsigned* `.app`/`.dmg`; macOS Gatekeeper will warn ("unidentified
  developer") and notarized distribution is required for sharing. To sign:
  - Apple Developer ID Application cert in the keychain.
  - Tauri v2 macOS signing env: `APPLE_CERTIFICATE`, `APPLE_CERTIFICATE_PASSWORD`,
    `APPLE_SIGNING_IDENTITY`, and for notarization `APPLE_ID`,
    `APPLE_PASSWORD` (app-specific), `APPLE_TEAM_ID`.
  - See https://v2.tauri.app/distribute/sign/macos/ and `.../distribute/macos-application-distribution/`.
- **icon.icns** must be generated (`tauri icon`) before a clean `tauri build`.
- **Auto-update** not wired. Tauri's updater plugin + a signed release feed
  (`tauri-plugin-updater`) is the path; out of scope here.
- **Universal binary.** The sidecar + Rust build target the host arch only. For
  a universal app, build the sidecar for both `aarch64`/`x86_64` and use
  `tauri build --target universal-apple-darwin`.
- **Bundle size.** The PyInstaller sidecar is ~100–250 MB (bundled CPython +
  deps). The spec excludes `tkinter`/`psycopg` (desktop is SQLite-only) to trim it.

## Status in this environment (2026-06-03)

The full scaffold, build scripts, and config above are committed and verified as
far as the environment allows, but **`tauri dev`/`tauri build` and the
PyInstaller bundle were NOT run here** because of a hard blocker:

- **Disk full.** The machine's data volume is at 100% (~0.5 GB free). A Rust
  toolchain (>1 GB) + Tauri `target/` (multi-GB) + a PyInstaller bundle
  (hundreds of MB) cannot fit. `rustup` install failed with
  `No space left on device`. Free several GB, then run the steps above.
- Rust/cargo are **not installed** (blocked by the above); install via rustup
  once there's disk.

What *was* verified: backend test suite green (`pytest`, ruff), the sidecar
entrypoint imports and resolves its config, all Tauri/JSON/Make config parses,
and the `next.config` change is gated so `next dev` is unaffected.
