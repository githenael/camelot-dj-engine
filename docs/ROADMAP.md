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

## Phase 5 - Live DJ Assistant  [~]  <-- CURRENT MILESTONE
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

## Phase 8 - Real-Time Deck Awareness  [ ]
- [ ] Detect active tracks / deck state
- [ ] Maintain MixState automatically (session monitoring; audio fallback)

## Phase 9 - Personalization  [ ]
- [ ] Track transition history, favorites, energy preferences
- [ ] Rerank recommendations from historical behavior

## Phase 10 - Community Intelligence  [ ]
- [ ] (Deferred until earlier phases complete) graph/embedding mix learning

---

## Cross-cutting track: UI/UX & design  [ ]
Not a phase — runs alongside features. Goal: a DJ-native aesthetic, not generic
cards. Tracks shown as **vinyl records** (circular, label center), distinct
**Library vs Live** identities, Camelot color-wheel key coding, deck/platter
visuals, and motion/feedback. Full scope in BACKLOG.md ("UI/UX overhaul"). Can be
scheduled as its own milestone once a feature phase is in a good place.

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
