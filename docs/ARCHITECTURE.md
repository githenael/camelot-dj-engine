# Architecture

> Living document. Update this whenever system design changes.

## 1. Product framing

Camelot is an **AI copilot for live DJ performance**, not just a track
recommender. The core abstraction the system is converging on is:

```
MixState -> Recommendation
```

A single "currently playing" track is just the degenerate case of a `MixState`
with one active track. Everything (set planning, live assistant, personalization)
operates against `MixState` so the same engine serves 1–4 active decks, intent,
and set progression.

## 2. High-level layout

```mermaid
flowchart TD
  UI["Next.js UI (App Router, TS)"] -->|REST /api/v1| API["FastAPI api/v1"]
  API --> ING["IngestionService"]
  API --> REC["RecommendationService"]
  API --> EXP["ExportService"]

  ING --> PAR["parsers: rekordbox (xml), serato (csv + binary)"]
  PAR --> SF["core/serato_format (pure tag codec)"]
  ING --> SLIB["serato_library (folder reader)"]

  REC --> ENG["core/recommendation (pure engine)"]
  ENG --> MT["core/music_theory (Camelot)"]
  ENG --> MIX["MixState + scorers + intent"]

  EXP --> RX["export/rekordbox_xml"]
  EXP --> SC["export/serato_crate"]
  SC --> SF

  ING --> REPO["repositories"] --> DB[("SQLite local-first / Postgres")]
  REC --> REPO
  EXP --> REPO
```

## 3. Clean-architecture layering

Dependency rule: outer layers depend on inner layers, never the reverse. The
domain (`core/*`) has **no I/O** and is fully unit-testable.

| Layer | Package | Responsibility | Depends on |
| --- | --- | --- | --- |
| API | `app/api` | HTTP routing, (de)serialization, DI | services, schemas |
| Schemas (DTO) | `app/schemas` | Pydantic request/response contracts | — |
| Services | `app/services` | Use-cases: ingestion, recommendation, export | repositories, core |
| Core / domain | `app/core` | Music theory, recommendation engine, MixState, Serato codec | — (pure) |
| Repositories | `app/repositories` | Data access / query composition | models, db |
| Models | `app/models` | SQLAlchemy ORM | db |
| Infra | `app/db`, `app/core/config` | Engine/session, settings | — |

## 4. Backend modules (current)

- `core/music_theory.py` — key string -> Camelot normalization.
- `core/recommendation/` — pure engine package:
  - `features.py` (`TrackFeatures`, `ScoreBreakdown`, `Recommendation`),
    `weights.py`, `params.py` (`ScoringParams`), `intent.py` (`Intent` profiles),
    `scorers/{bpm,harmonic,energy,genre}.py`, `engine.py`
    (`recommend`, `score_candidate`), and `mixstate.py`
    (`MixState`, `ActiveTrack`, `recommend_for_mix`).
- `core/planning/` — pure set planner: `energy_curve.py` (curve modeling) and
  `planner.py` (`plan_set` beam search reusing the transition scorer).
- `core/serato_format.py` — pure tag codec for Serato binary files.
- `core/live/` — pure live deck-awareness: `state.py` (`DeckSignal`,
  `LiveSnapshot`) and `sources/` (`base.LiveSource`, `simulator.SimulatorSource`,
  `serato_history.SeratoHistorySource` + `parse_session`/`current_decks`,
  `now_playing_file.NowPlayingFileSource` + `parse_now_playing`).
- `services/parsers/` — `RekordboxParser` (XML), `SeratoParser` (CSV + binary),
  `serato_binary.py` (database V2 + crate read/write), `base.py` (`ParsedTrack`).
- `services/serato_library.py` — read a local `_Serato_` folder (db + crates).
- `services/ingestion.py` — parse + persist (upload or local path).
- `services/recommendation_service.py` — DB <-> engine bridge.
- `services/export/` — Rekordbox XML + Serato crate writers + `ExportService`.
- `services/set_planner_service.py` — DB <-> set planner bridge.
- `services/live/` — `matcher.TrackMatcher` (reported deck -> stored track) and
  `session_service.LiveSessionService` (one session per workspace, in memory).
- `api/v1/endpoints/` — `tracks`, `imports`, `recommendations`, `exports`,
  `sets`, `live`, `meta`. Online mode (`HOSTED=true`) is described in `online.md`.

## 5. Data model

See [`database-schema.md`](database-schema.md). Entities: `libraries`,
`tracks` (raw + normalized metadata incl. `camelot`, `energy`, `comment`),
`playlists`, `playlist_tracks` (ordered).

## 6. Recommendation model

See [`recommendation-algorithm.md`](recommendation-algorithm.md). Weighted sum of
four pure scorers (harmonic, BPM, energy, genre), reshaped by `ScoringParams`
and `Intent` profiles, producing a 0–100 confidence plus ranked reasons.

`MixState` derives a synthetic **anchor** `TrackFeatures` from the active tracks
(BPM mean / primary key & energy, with optional target overrides), excludes
active-deck tracks from candidates, then reuses the same scorers.

### Frontend modes
The UI has three modes (design language in [`DESIGN.md`](DESIGN.md): Liquid Glass
+ vinyl). **Library** is the single-track flow (`GET /recommendations/{id}`) shown
as a vinyl-record grid. **Live assistant** is a Rekordbox/Serato-style
**performance booth** (`PerformanceBooth.tsx`): a 4-slot deck rack of `Deck.tsx`
(spinning `Platter.tsx` jog wheels, `Waveform.tsx` strips, BPM/key/time) fed by a
`BrowserTable.tsx` collection via **drag-to-deck** (HTML5 DnD) or click-to-load.
The decks form a client-side `MixState` (fixed slots, last = MASTER/primary) and
call `POST /recommendations/mix`, re-scoring whenever decks/intent change. A
**Live-sync** toggle starts a backend session (`POST /live/start`) and polls
`GET /live/state` (~2.5s), mirroring "what's playing" into the same deck slots —
so live recommendations follow automatically. **Set planner**
(`SetPlanner.tsx`) calls `POST /sets/plan`
and renders the sequence, per-step transitions, an energy-curve chart, and export.

## 7. Local-first & integrations

See [`local-first-and-integrations.md`](local-first-and-integrations.md). SQLite
under `~/.camelot` by default; metadata only (never audio). Rekordbox via XML
interchange; Serato via binary `database V2` + `.crate` read/write. Packaging
target: local web server **and** a Tauri desktop app (§8).

## 8. Desktop packaging layer

Camelot ships as a double-click app (no manual `localhost`) via **Tauri v2** —
a system-WebView window + a small Rust shell — with the FastAPI backend bundled
as a **PyInstaller sidecar**. Full runbook: [`desktop-packaging.md`](desktop-packaging.md).

```mermaid
flowchart LR
  subgraph APP["Camelot.app (Tauri v2)"]
    SHELL["Rust shell (desktop/src-tauri/src/main.rs)"]
    WV["System WebView<br/>static Next.js export (frontend/out)"]
    SC["camelot-server sidecar<br/>(PyInstaller: FastAPI + uvicorn)"]
  end
  SHELL -->|spawn on setup / kill on exit| SC
  SHELL --> WV
  WV -->|fetch http://127.0.0.1:8420| SC
  SC --> DB[("~/.camelot/camelot.db")]
```

- **`desktop/src-tauri/`** — Tauri project. `main.rs` spawns the sidecar via
  `tauri-plugin-shell` on `setup` and kills it on `RunEvent::Exit`;
  `tauri.conf.json` declares the window ("Camelot", 1280×820, min 1024×680),
  `frontendDist: ../../frontend/out`, and `externalBin: binaries/camelot-server`;
  `capabilities/default.json` grants the sidecar-spawn permission.
- **Frontend** — built with `NEXT_OUTPUT_EXPORT=true` → static `out/`; this is an
  opt-in flag in `next.config.mjs`, so `next dev` and Docker `next start` are
  unchanged. Viable because all pages are client components fetching at runtime
  (`lib/api.ts`), so there is no SSR data fetching to lose.
- **Backend** — `backend/desktop_sidecar.py` is the PyInstaller entrypoint:
  configures CORS for the `tauri://localhost` WebView origin, then
  `uvicorn.run(app, host, port)` on `127.0.0.1:8420` against the same
  `~/.camelot` SQLite db. Built by `backend/scripts/build_sidecar.sh` into a
  target-triple-named binary Tauri's `externalBin` resolves.
- **Coexistence** — the desktop port (`8420`) is distinct from the dev backend
  (`8000`), so the packaged app and the dev stack can run simultaneously.

## 9. Testing

`pytest` over an in-memory SQLite db; pure-core scorers tested directly; parsers
tested against committed fixtures (XML, CSV, synthetic Serato binary). CI runs
ruff + pytest (backend) and `next build` (frontend).
