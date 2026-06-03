# Backlog

> Future ideas and tasks not yet scheduled. Pull items into ROADMAP.md when
> they become the active milestone.

## Recommendation / engine
- Set planner (Phase 3): beam/greedy search over MixState transitions to build a
  full set from start genre -> end genre with a target duration + energy curve.
- Genre-blend awareness in the MixState anchor (currently uses the primary
  deck's genre; consider multi-genre blend scoring).
- Learned weights from accept/reject feedback (Phase 9).
- Phrase-/structure-aware transition scoring; vocal-clash detection.
- Real energy from audio analysis instead of the BPM-derived proxy.

## Live / MixState
- Persisted/session MixState with timeline (timeInSet, history) (Phases 5, 8).
- Live recommendation refresh + side-panel UI (Phase 5).
- Deck/session monitoring for Rekordbox & Serato; audio fallback (Phase 8).
- **True played/pitched BPM** via Pro DJ Link real-time telemetry (Serato history
  is catalog-only). Show live tempo + pitch % on each deck.
- Beat-accurate countdown using live position/length from Pro DJ Link instead of
  the current start-time estimate.

## Integrations
- Rekordbox track history / session ingestion.
- Serato session/history ingestion; deck awareness where feasible.
- Two-way sync UX (write crate into `_Serato_/Subcrates`, import XML helper).

## Platform / infra
- Alembic migrations (replace `create_all`); migration for `comment` and future
  columns.
- Tauri desktop shell + PyInstaller backend sidecar; one-command launcher.
- Bump CI actions to Node 24 before the June 2026 deprecation.
- Integration tests against ephemeral Postgres (testcontainers).
- Structured logging + request tracing.

## UI/UX overhaul — DJ-suited aesthetic (epic)
Goal: move from a generic "cards in boxes" layout to a tactile, DJ-native feel.
- Tracks as **vinyl records**: circular discs with a label center showing
  title/artist, key/BPM around the rim; subtle spin/hover motion.
- **Distinct Library vs Live identities**: Library = browse/crate-digging feel
  (grid of records, filters, sort); Live = a "booth" feel (decks as spinning
  platters, the mix anchor as a center console, suggestions as a queue).
- Camelot **color wheel** coding for keys (standard 12A/12B color map) on discs,
  pills, and the harmonic bars.
- Deck/platter visualization for active tracks; cue suggestion "drops the needle".
- Motion/feedback: animated score bars, transition-quality glow, drag-to-deck.
- Accessibility: keep text legible on discs; honor reduced-motion; keyboard nav.
- Responsive: discs reflow to a list on small screens.
- Foundation work: design tokens/theme, a reusable `<VinylTrack>` component,
  optional Tailwind or CSS-module cleanup before the visual pass.

## UX (smaller items)
- Richer library browser (filter by BPM/key/genre, sort, playlists view).
- Drag-to-queue; waveform stub.
- Show data source / provenance per track in the UI.
- Toasts/empty/loading states polish.
