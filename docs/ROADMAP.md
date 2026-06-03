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

## Phase 3 - Set Planning  [ ]
Generate full set journeys (start/end genre, duration, energy curve).
- [ ] Set planner service (beam/greedy search over MixState transitions)
- [ ] Energy curve modeling
- [ ] Suggested sequence + transitions + alternates

## Phase 4 - Live Mix State  [~]  <-- CURRENT MILESTONE
Represent what is happening live and make it the recommendation input.
- [x] `MixState` + `ActiveTrack` model (activeTracks, bpm, key, genre, energy,
  timeInSet, target overrides) in `core/recommendation/mixstate.py`
- [x] Support 1-4 active decks; derives a synthetic anchor; excludes active decks
- [x] Recommendation entry point: `recommend_for_mix(MixState)` reusing the
  scorers; single-active-track case matches the existing `recommend(seed)`
- [x] API: `POST /api/v1/recommendations/mix`
- [ ] Persisted/session MixState with a timeline (currently a per-request model)
- [ ] Frontend wiring (lands with the Phase 5 live panel)

## Phase 5 - Live DJ Assistant  [ ]
- [ ] Side-panel live recommendation UI
- [ ] Current-state display + live refresh
- [ ] Explanations in the live panel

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

## Status summary
- Foundations (Phases 1, 2) complete; Rekordbox/Serato import+export (6, 7)
  substantially complete.
- **Phase 4 backend/API landed**: `MixState` is now the recommendation input
  (`POST /api/v1/recommendations/mix`); the single-track path is the one-deck
  case. Chosen over Phase 3 because it is the core architecture Set Planning and
  the Live Assistant build on (see DECISIONS.md).
- Next: Phase 5 frontend live panel on top of the new endpoint, then Phase 3
  (Set Planning) as a search over MixState transitions.
