# Roadmap

> Living document. Update progress here on every meaningful change.
> Legend: [x] done · [~] partial / in progress · [ ] not started

Core abstraction the roadmap drives toward: **`MixState -> Recommendation`**.

## Phase 1 - Library Intelligence  [x]
Understand a DJ's collection.
- [x] Import Rekordbox libraries (XML)
- [x] Import Serato libraries (CSV + native `database V2` / `.crate`)
- [x] Normalize metadata into a unified track model
- [x] Store tracks (libraries / tracks / playlists / playlist_tracks)
- [x] BPM, key (Camelot), genre captured; playlists/crates parsed
- [~] Library browser (track list + search exists; richer browser later)
- [x] Metadata/ingestion service
- [x] Library management: list libraries with track counts + delete (`DELETE
  /api/v1/libraries/{id}`, cascades) to clean up duplicate/stale imports
- [x] Availability filtering: hide tracks whose file is missing (unplugged USB /
  deleted / stale XML), normalizing `file://` URIs (`core/availability.py`)

## Phase 2 - Recommendation Engine  [x]
- [x] BPM, harmonic (Camelot), genre, energy scoring
- [x] Ranked recommendations + numeric scores
- [x] Human-readable explanations
- [x] Configurable weights + `ScoringParams` + `Intent` profiles

## Phase 3 - Set Planning  [~]  <-- CURRENT MILESTONE
Generate full set journeys (start/end genre, duration, energy curve).
- [x] Set planner service: beam search over transitions (`core/planning/planner.py`)
- [x] Energy curve modeling: build / peak / wave / cooldown / steady
- [x] Suggested sequence + per-step transitions + reasons + flow score
- [x] API `POST /api/v1/sets/plan`; UI "Set planner" tab with energy chart + export
- [x] "Vibe" presets (genre→BPM band: afrobeats 80-99, amapiano 110-120, ...)
  + editable Min/Max BPM range constrain the candidate pool
- [ ] Alternate paths (beam exposes them internally; not surfaced yet)
- [ ] Per-curve / per-section weighting tuning

## Phase 4 - Live Mix State  [~]  <-- CURRENT MILESTONE
Represent what is happening live and make it the recommendation input.
- [x] `MixState` + `ActiveTrack` model (activeTracks, bpm, key, genre, energy,
  timeInSet, target overrides) in `core/recommendation/mixstate.py`
- [x] Support 1-4 active decks; derives a synthetic anchor; excludes active decks
- [x] Recommendation entry point: `recommend_for_mix(MixState)` reusing the
  scorers; single-active-track case matches the existing `recommend(seed)`
- [x] API: `POST /api/v1/recommendations/mix`
- [ ] Persisted/session MixState with a timeline (currently a per-request model)
- [x] Frontend wiring (Live assistant, Phase 5)

## Phase 5 - Live DJ Assistant  [~]
- [x] Live assistant view (Library/Live mode toggle)
- [x] Current mix-state display: 1-4 active decks + derived "mixing toward" anchor
- [x] Live recommendation updates: re-scores on every deck/intent change; manual Refresh
- [x] Cue-to-deck flow advances the mix; per-signal bars + reasons explanations
- [x] Export the live set (decks + suggestions) to Rekordbox/Serato
- [ ] Persisted session timeline / WebSocket push (next)
- [ ] Auto-advance from real deck state (depends on Phase 8)

## Phase 6 - Rekordbox Integration  [~]
- [x] XML import
- [x] Playlist export (DJ_PLAYLISTS XML)
- [ ] Track history / session ingestion
- [ ] Session awareness

## Phase 7 - Serato Integration  [~]
- [x] Crate + `database V2` import
- [x] Crate export
- [ ] Session history ingestion
- [ ] Deck awareness

## Phase 8 - Real-Time Deck Awareness  [~]  <-- CURRENT MILESTONE
- [x] Pluggable **live-source engine**: `LiveSource.poll() -> LiveSnapshot`
  (`app/core/live/`), a fuzzy **matcher** resolving reported decks to library
  tracks, and a single in-process **session** (`LiveSessionService`)
- [x] **Simulator** source: zero-dependency auto-DJ that drives the booth live
  (greedy set built with the recommendation engine) — demo + test fixture
- [x] **Serato live history** source: reads the newest
  `_Serato_/History/Sessions/*.session` directly (deck/path/title/artist/BPM/key
  from reverse-engineered `adat` fields) — real, no extra hardware
- [x] **Online sync**: the page follows Serato's history from the browser, and
  `bridge/rekordbox_helper.py` reports Rekordbox's play history (see `online.md`)
- [ ] Try both online routes during a real set
- [x] **Now-playing file** source: universal JSON contract any DJ-software bridge
  can write (`~/.camelot/now_playing.json`), local-first
- [x] **Path-based matching**: resolve reported decks to library tracks by file
  path (exact + basename) before title/artist
- [x] API: `POST /live/start`, `POST /live/stop`, `GET /live/state`
- [x] Booth **Live-sync**: toggle + source select + 2.5s polling auto-populates
  the deck slots; live recommendations follow automatically
- [x] **Read-only when synced**: decks are Serato-driven, so manual queue/load/
  drag/eject is hidden (you queue in Serato, Camelot mirrors + suggests)
- [x] **Time-remaining countdown** per deck (start time + track length) with a
  "SWITCH SOON" warning under 30s
- [ ] Rekordbox **Pro DJ Link** bridge (needs CDJs / PERFORMANCE mode; contract
  in [`local-first-and-integrations.md`](local-first-and-integrations.md)). Also
  the only path to **true played/pitched BPM** (Serato history is catalog-only).
- [ ] WebSocket/SSE push instead of polling; persisted session timeline

## Phase 11 - Desktop packaging  [x]
Ship Camelot as a launchable app (no manual `localhost`): bundle the Next.js UI
+ FastAPI backend behind one window. **Tauri** (system WebView + Rust shell)
with the Python backend as a **PyInstaller sidecar**; Electron is the heavier
fallback. Full runbook: [`desktop-packaging.md`](desktop-packaging.md).
- [x] Scaffold the Tauri v2 shell (`desktop/src-tauri/`): window "Camelot",
  spawns the backend sidecar on launch + kills it on exit (`src/main.rs`),
  `externalBin` + shell capability wired.
- [x] Next.js **static export** (`output: 'export'` gated by `NEXT_OUTPUT_EXPORT`
  so dev/Docker are unchanged); API base URL baked in via `NEXT_PUBLIC_API_URL`
  at export time (sidecar on `127.0.0.1:8420`).
- [x] Backend **sidecar** entrypoint + PyInstaller spec + `build_sidecar.sh`
  (target-triple naming), `Makefile` targets, runbook doc.
- [x] Built end-to-end (Rust 1.96 + Tauri v2 CLI + PyInstaller 6.11): `tauri build`
  produces `Camelot.app` (~23 MB) and `Camelot_0.1.0_aarch64.dmg` (~21 MB).
  Launching the app auto-starts the sidecar; `/health` + `/api/v1/libraries`
  serve real `~/.camelot` data; quitting shuts the sidecar down.
- [ ] Code signing + notarization (currently unsigned `.app`/`.dmg`); auto-update.

## Phase 9 - Personalization  [ ]
- [ ] Track transition history, favorites, energy preferences
- [ ] Rerank recommendations from historical behavior

## Phase 10 - Community Intelligence  [ ]
- [ ] (Deferred until earlier phases complete) graph/embedding mix learning

---

## Cross-cutting track: UI/UX & design  [~]
DJ-native aesthetic. Spec in [`DESIGN.md`](DESIGN.md).
- [x] Apple "Liquid Glass" material (blur + SVG refraction + edge light +
  specular), with graceful fallback; animated aurora backdrop
- [x] Tracks as **vinyl records** (grooves, key-colored label, key+BPM center,
  hover spin, selected glow) in a responsive grid
- [x] Camelot **color-wheel** key coding (`lib/camelot.ts`)
- [x] Distinct **Library / Live / Planner** moods (accent gradients)
- [x] Reduced-motion support
- [x] **Performance booth** (Live mode): Rekordbox/Serato-style 4-deck rack with
  spinning **platters** (jog wheels), faux **waveforms**, BPM/key/time readouts,
  a Rekordbox-style **collection browser**, and **drag-to-deck** (drop a row onto
  a deck) plus click-to-load. Decks drive the live MixState recommendations and
  are the surface a future Rekordbox/Serato sync (Phase 8) will populate.
- [ ] Real waveform/artwork data (replaces faux waveform) once analysis/sync lands
Full backlog in BACKLOG.md ("UI/UX overhaul").

---

## Status summary
- Foundations (Phases 1, 2) complete; Rekordbox/Serato import+export (6, 7)
  substantially complete.
- **Phase 4 landed**: `MixState` is the recommendation input
  (`POST /api/v1/recommendations/mix`); the single-track path is the one-deck case.
- **Phase 5 (core) landed**: a Live assistant UI drives `MixState` across 1-4
  decks with live re-scoring, explanations, cue-to-deck, and set export.
- **Phase 3 (core) landed**: beam-search Set planner with energy-curve modeling,
  a `POST /sets/plan` endpoint, and a "Set planner" UI tab (energy chart + export).
- Next options: surface alternate set paths, the DJ-aesthetic UI track (below),
  or finish Phase 5's persisted session timeline.
