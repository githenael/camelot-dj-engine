# Decision Log

> Append-only record of meaningful architectural/product decisions.
> Newest first. Format: date - decision - rationale - status.

## 2026-12-26 - UI: a flat transit map instead of glass
- Decision: Replace the glass panels, aurora, gradients and glows with solid
  colors, one typeface and thick lines, matching Drake Number. Keys are line
  bullets, suggestions branch off the playing track, a set is one line.
- Decision: Library is a list instead of a grid of records, so more tracks fit
  and titles are readable. Records stay on the live decks.
- Decision: Remove the placeholder waveforms (they were random shapes) and the
  leftover drag-to-deck code, which nothing used since the booth became a mirror.
- Rationale: The old look was generic and hard to read.
- Status: adopted.

## 2026-12-26 - Online version with live sync
- Decision: Host the same app behind `HOSTED=true` rather than fork a demo. Each browser
  gets a private workspace keyed by a random id sent as a header, enforced in
  `TrackRepository` (the only place that queries), with no accounts.
- Decision: Live state is **pushed** from the DJ's computer (`PushedSource`). Serato is
  read by the page through the File System Access API; the raw session file is sent so
  there is one parser, in Python. Rekordbox needs a local helper.
- Decision: For Rekordbox, read the play history in its database instead of Pro DJ Link.
  It works with any controller and no network setup. The cost: tracks appear only after
  Rekordbox's "Playback time setting", and there's no deck number or played tempo. Pro
  DJ Link stays open for that.
- Decision: Sessions stay in process memory, so the hosted backend runs as one replica.
- Tested: a changing Serato history in Chrome and the helper against an encrypted
  database in Rekordbox's schema. Not yet tested against either app during a real set.
- Status: adopted.

## 2026-06-03 - Desktop packaging: Tauri v2 + PyInstaller sidecar (Phase 11)
- Decision: Package Camelot as a desktop app with **Tauri v2** (system WebView +
  Rust shell), **not Electron**. The Rust shell spawns the FastAPI backend as a
  bundled **PyInstaller sidecar** on launch and terminates it on exit. Runbook:
  [`desktop-packaging.md`](desktop-packaging.md); scaffold in `desktop/src-tauri/`,
  `backend/desktop_sidecar.py`, `backend/camelot-sidecar.spec`.
- Decision: Frontend ships as a **Next.js static export**, gated behind
  `NEXT_OUTPUT_EXPORT=true` in `next.config.mjs` so `next dev` and Docker
  `next start` are untouched. Safe because every page is a client component that
  fetches at runtime (`lib/api.ts`) — no SSR data fetching. The API base URL is
  baked in at export time via `NEXT_PUBLIC_API_URL`.
- Decision: The sidecar binds a **dedicated loopback port `8420`** (not the dev
  backend's `8000`) so the packaged app and the dev stack coexist; uses the same
  `~/.camelot` SQLite data dir; CORS allows the `tauri://localhost` WebView origin.
- Rationale: Tauri avoids bundling Chromium (far smaller than Electron) and the
  clean API/service layering means the same `app.main:app` runs unchanged behind
  the WebView. PyInstaller keeps the Python backend a self-contained binary with
  no user-visible Python/venv setup. Electron stays the documented fallback only
  if the Rust toolchain proves unworkable.
- Decision: The frontend export uses a dedicated `distDir` (`.next-desktop`) that
  Tauri's `frontendDist` points at, so an export never clobbers a running
  `next dev` server's `.next` cache (the two run side by side).
- Status: **adopted and built end-to-end** (2026-06-03, macOS 15 / Apple Silicon).
  Rust 1.96 + Tauri v2 CLI + PyInstaller 6.11 installed cleanly; `tauri build`
  produced `Camelot.app` (~23 MB) and `Camelot_0.1.0_aarch64.dmg` (~21 MB).
  Launching the app auto-spawns the sidecar; `/health` and `/api/v1/libraries`
  (real `~/.camelot` data) return 200; quitting releases the port. Backend
  tests/ruff green. Only the bundle signing/notarization and auto-update remain
  out of scope (see runbook).
- Supersedes the 2026-06-03 "Packaging: local web server now, Tauri later" entry
  (below), which is now in progress rather than merely planned.

## 2026-06-03 - Trim to a Serato-first workflow + hide missing files
- Decision: Hide tracks whose audio file no longer resolves on disk (unplugged
  USB, deleted, stale XML entries) from the picker, browser, and recommendation/
  planner pools. `core/availability.py` normalizes rekordbox `file://` URIs and
  Serato absolute paths with a 30s TTL cache; tracks with no path stay visible.
- Decision: Set planner is driven by a "vibe" preset (genre→BPM band) + editable
  Min/Max BPM rather than start/end genre selects — library genre tags are too
  sparse/unreliable, tempo is the dependable lever.
- Decision: The Live booth is a **pure read-only mirror**. Removed manual
  deck-building (drag-to-deck, browser load, eject, clear-all), the booth export
  panel, and the speculative "now-playing file" source from the UI (kept in the
  backend). You queue in Serato; Camelot reflects + suggests.
- Decision: Removed decorative per-row waveforms from the collection browser
  (kept the deck waveforms). Added library management (list + delete) so
  duplicate/stale imports can be cleaned up.
- Status: adopted.

## 2026-06-03 - Live mode: read-only when synced + countdown; no played BPM
- Decision: When Live-sync is active the decks are driven by the source (Serato),
  so all manual queueing is removed — recommendation "Load" buttons, browser
  load/drag, and deck eject are hidden. Suggestions become informational (you
  queue in Serato; Camelot mirrors and advises). Manual loading stays available
  when sync is off (simulator/manual exploration).
- Decision: Add a per-deck **time-remaining countdown** driven by the on-air
  start time (`DeckSignal.started_at`, from Serato `adat` field 28) plus the
  matched track's length, ticking client-side; warn ("SWITCH SOON") under 30s.
  It is explicitly an estimate (original tempo, play-from-start assumed).
- Decision: Do **not** synthesize a "played BPM". Serato history records only the
  tagged catalog BPM (integer, no pitch); true pitched tempo requires Pro DJ Link
  real-time telemetry. Live mode shows catalog BPM and defers played BPM to the
  Pro DJ Link bridge rather than guessing.
- Status: adopted (frontend gating + countdown; backend `started_at` plumbing).

## 2026-06-03 - Live-sync engine: pluggable sources + file contract (Phase 8)
- Decision: Implement live deck awareness as a **pluggable source** engine
  (`app/core/live/`): a `LiveSource.poll() -> LiveSnapshot` contract, a fuzzy
  `TrackMatcher` that resolves reported decks to library tracks, and a single
  in-process `LiveSessionService` exposed via `POST /live/start`, `POST
  /live/stop`, `GET /live/state`. The booth polls `state` (~2.5s) and mirrors
  decks into the existing fixed slots, so live recommendations follow for free.
- Decision: Ship three sources — a **Simulator** (zero-dependency auto-DJ that
  drives the booth live and doubles as a deterministic test fixture), a **Serato
  live history** source (reads the newest `_Serato_/History/Sessions/*.session`
  directly), and a **now-playing JSON file** source that defines a universal
  contract any bridge can write (`~/.camelot/now_playing.json`).
- Decision: For Serato, read the history session files directly as a built-in
  source (the backend is local) rather than via an out-of-process bridge — it
  needs only Serato DJ, no hardware. The `adat` field ids (deck=31, path=2,
  title=6, artist=7, bpm=15, key=51, start=28, end=29) were reverse-engineered
  against real session files and round-tripped in tests. Add **path-based
  matching** to `TrackMatcher` since session rows carry the file path.
- Decision: Defer **Rekordbox real-time capture** to an out-of-process **Pro DJ
  Link** bridge that writes the file contract — Rekordbox exposes no private DB
  API and needs CDJs / PERFORMANCE mode on the network. Keeping it an adapter
  avoids heavy, fragile deps in the core and keeps the engine vendor-neutral.
- Rationale: A vendor-neutral `LiveSource` makes the hard, hardware-dependent
  integrations a data-source swap, not an app rewrite, while the simulator gives
  a genuinely working, demoable, testable live experience today. Polling (vs.
  WebSocket) is the smallest reliable first step; SSE/WS push is a later upgrade.
- Status: adopted (engine + 3 sources incl. real Serato + path matching + API +
  booth Live-sync + tests). Rekordbox Pro DJ Link bridge and push transport
  remain open in Phase 8.

## 2026-06-03 - Introduce `MixState` as the recommendation input (Phase 4 before Phase 3)
- Decision: Make `MixState -> Recommendation` the core abstraction now, ahead of
  Set Planning, by adding a `MixState`/`ActiveTrack` model and a
  `recommend_for_mix()` engine entry point. The existing single-track
  `recommend(seed, ...)` remains as the one-active-track case.
- Rationale: The product vision names `MixState` the core abstraction; Set
  Planning (Phase 3) and the Live Assistant (Phase 5) both build on it. Building
  Set Planning first on the Track->Recommendation model would create rework.
  Engineering priority #1 is correct architecture.
- Status: adopted (backend + API). Additive and backwards compatible — existing
  `GET /recommendations/{id}` and all prior tests unchanged. Anchor derivation:
  BPM/energy averaged across active decks (target-overridable); key/genre from
  the primary (highest) deck; active decks excluded from candidates.

## 2026-06-03 - Live mode = Rekordbox/Serato-style performance booth
- Decision: Rebuild Live mode as a DJ-software-style booth: a fixed 4-deck rack
  (`PerformanceBooth` / `Deck` / `Platter` / `Waveform`) above a Rekordbox-style
  collection table (`BrowserTable`). Tracks load via **drag-to-deck** (HTML5 DnD)
  or click/double-click. Platters are spinning jog wheels with key-colored labels;
  waveforms are deterministic (seeded by track id) placeholders.
- Decision: Model decks as **fixed slots** (`(Track|null)[4]`, last filled =
  MASTER/primary) rather than an ordered list, so a slot maps 1:1 to a physical
  deck — the same shape a future Rekordbox/Serato live-sync (Phase 8) can push
  "what's playing" into. Active slots still feed `POST /recommendations/mix`.
- Rationale: Matches the mental model of real DJ software (the user's reference
  screenshots) and makes the eventual deck-state sync a data-source swap, not a UI
  rewrite. No audio is required yet; faux waveforms keep it pure-frontend.
- Status: adopted. Real waveform/artwork + live deck sync deferred to Phase 8.

## 2026-06-03 - UI: Apple "Liquid Glass" + vinyl records (design track)
- Decision: Adopt a Liquid-Glass aesthetic (per a new `docs/DESIGN.md`, in the
  spirit of voltagent/awesome-design-md): translucent panels with
  `backdrop-filter` blur+saturate, an SVG `feTurbulence`/`feDisplacementMap`
  refraction behind `@supports (backdrop-filter: url())` (Chromium), edge-light
  borders + specular sheens, over an animated aurora backdrop.
- Decision: Tracks are rendered as **vinyl records** (`VinylTrack`) with a
  Camelot color-wheel label (`lib/camelot.ts`), not rectangles. Modes carry
  distinct accent moods (Library violet / Live teal / Planner amber).
- Rationale: A DJ-native, premium feel that differentiates from generic
  dashboards. Pure CSS + one SVG filter; no new deps; degrades gracefully and
  honors reduced-motion.
- Status: replaced on 2026-12-26.

## 2026-06-03 - Set planner: beam search reusing the transition scorer (Phase 3)
- Decision: Plan a set with a small beam search (`core/planning/planner.py`).
  Each step's objective blends transition quality (existing `score_candidate`),
  energy-fit to the slot's curve target, and a genre goal that ramps in near the
  end. Energy curves modeled as pure functions (build/peak/wave/cooldown/steady).
- Decision: Set length is derived from requested duration / average track length
  (fallback 240s); the opener defaults to the lowest-energy track of the start
  genre (or library). Service resolves DB, pure planner does the rest.
- Rationale: Reuse the validated scoring instead of a second model; beam (not
  pure greedy) avoids dead-ends without heavy search cost.
- Status: adopted. Backend + API + "Set planner" UI tab. Alternate-path surfacing
  deferred (the beam already tracks them).

## 2026-06-03 - Live assistant re-scores on state change (no polling)
- Decision: The Live assistant (Phase 5) re-fetches `/recommendations/mix`
  whenever the active decks or intent change (with request cancellation), plus a
  manual Refresh. No timed polling, because the candidate library is static
  server-side; "live" means reactive to mix-state changes.
- Decision: Cue-to-deck appends the chosen track as a new active deck (capped at
  4, FIFO when full), so picking a suggestion advances the MixState and triggers
  the next round of suggestions.
- Rationale: Honest behavior given current data; WebSocket push + a persisted
  session timeline are deferred to the rest of Phase 5 / Phase 8.
- Status: adopted.

## 2026-06-03 - Project-memory docs are canonical and uppercase
- Decision: Maintain `ROADMAP.md`, `ARCHITECTURE.md`, `DECISIONS.md`,
  `BACKLOG.md` under `docs/`. Consolidated the former lowercase `roadmap.md` /
  `architecture.md` into these (the filesystem is case-insensitive).
- Rationale: Keep documentation in lockstep with implementation per directive.
- Status: adopted.

## 2026-06-03 - Recommendation engine split into a package with intent
- Decision: `core/recommendation.py` -> `core/recommendation/` package
  (per-signal scorers, `ScoringParams`, `Weights`, `Intent` profiles, engine).
- Rationale: testability, configurability, and room for new signals without
  touching the API or DB. Public import path preserved.
- Status: adopted (commit `bb3bfc9`).

## 2026-06-03 - Serato handled as native binary, not just CSV
- Decision: Parse Serato's `database V2` (metadata catalog) and `.crate` (path
  lists) via a pure tag codec; join crates to the database by file path; write
  `.crate` files for export.
- Rationale: Real Serato libraries are binary; CSV is a lossy manual export.
- Status: adopted (commit `c2a5468`).

## 2026-06-03 - Exports use standard interchange files
- Decision: Rekordbox export = importable `DJ_PLAYLISTS` XML; Serato export =
  drop-in `.crate`.
- Rationale: Neither vendor exposes a sanctioned write API; these are the
  reliable round-trip paths.
- Status: adopted (commit `550facd`). Limitation documented.

## 2026-06-03 - Local-first storage, metadata only
- Decision: Default to SQLite under `~/.camelot`; never read or upload audio.
  Add a path-based local import endpoint for on-machine use.
- Rationale: Portability and privacy for a DJ's library.
- Status: adopted (commit `8ec13ea`).

## 2026-06-03 - Packaging: local web server now, Tauri later
- Decision: Ship as a local web server for now; target Tauri + PyInstaller
  sidecar for desktop packaging rather than Electron.
- Rationale: Lighter footprint; the Python backend makes immediate bundling
  costly. Clean layering keeps the path open.
- Status: in progress — see the 2026-06-03 Tauri v2 + PyInstaller sidecar entry
  at the top (scaffold landed; build blocked by disk).
