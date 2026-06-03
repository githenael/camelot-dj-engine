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
- [~] `MixState` model (activeTracks, bpm, key, genres, energy, timestamp, timeInSet)
- [~] Support 1-4 active tracks
- [~] Recommendation refactor: recommend against `MixState`
- [ ] Persisted/session MixState (later; in-memory request model first)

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
- **Active milestone: Phase 4 - introduce `MixState` as the recommendation
  input** (chosen over Phase 3 because it is the core architecture that Set
  Planning and the Live Assistant build on; see DECISIONS.md).
- Next after Phase 4: Phase 3 (Set Planning) on top of MixState, then Phase 5
  (Live Assistant UI).
