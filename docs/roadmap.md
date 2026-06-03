# Implementation Roadmap

Tasks ordered by difficulty / dependency. The ✅ items are delivered in the MVP
starter code in this repository; the rest are the path to production.

## Phase 0 — Project setup ✅ (easy)
1. ✅ Repo scaffold, `.gitignore`, README.
2. ✅ docker-compose with Postgres + backend + frontend.
3. ✅ Backend `requirements.txt`, settings via env vars.
4. ✅ Frontend Next.js + TypeScript app shell.

## Phase 1 — Domain core ✅ (easy → medium)
5. ✅ Music theory module: key → Camelot normalization (handles `Am`, `8A`,
   `F#min`, `Abm`, etc.).
6. ✅ Pure recommendation engine (BPM, harmonic, energy, genre) over dataclasses.
7. ✅ Unit tests for music theory + scoring (no DB needed).

## Phase 2 — Persistence ✅ (medium)
8. ✅ SQLAlchemy models: `libraries`, `tracks`, `playlists`, `playlist_tracks`.
9. ✅ DB session/dependency wiring; `create_all` bootstrap.
10. ✅ `TrackRepository` (CRUD, candidate pool query, idempotent upsert).
11. ⏳ Replace `create_all` with **Alembic** migrations.

## Phase 3 — Ingestion ✅ (medium)
12. ✅ Parser interface + `RekordboxParser` (XML) and `SeratoParser` (CSV).
13. ✅ Format sniffing + normalization (key→Camelot, energy proxy).
14. ✅ `IngestionService` with import summary (counts, skipped, warnings).
15. ⏳ Streaming/async ingestion for very large libraries (background worker).

## Phase 4 — API ✅ (medium)
16. ✅ `POST /api/v1/imports` (multipart upload).
17. ✅ `GET /api/v1/tracks` (list/search/filter), `GET /api/v1/tracks/{id}`.
18. ✅ `GET /api/v1/recommendations/{track_id}` with weight overrides.
19. ✅ CORS, error handling, OpenAPI docs.

## Phase 5 — Frontend ✅ (medium)
20. ✅ Import panel (upload + source select).
21. ✅ Track picker with search.
22. ✅ Recommendation list with confidence + explanation cards.
23. ⏳ Now-playing "deck" UI, drag-to-queue, waveform stub.

## Phase 6 — Quality & hardening (medium → hard)
24. ⏳ Integration tests (API against ephemeral Postgres via testcontainers).
25. ⏳ Frontend tests (React Testing Library + Playwright e2e).
26. ⏳ CI pipeline (lint, type-check, test, build images).
27. ⏳ Structured logging + request tracing.

## Phase 7 — Advanced intelligence (hard)
28. ⏳ Feedback loop: log accept/reject, learn personalized weights.
29. ⏳ Audio-analysis ingestion (extract BPM/key/energy from files directly).
30. ⏳ Multi-track set planning (beam search over a whole DJ set, not just next-1).
31. ⏳ Vocal-clash & phrase-aware transition scoring.

## Phase 8 — Productionization (hard)
32. ⏳ AuthN/AuthZ + multi-user libraries.
33. ⏳ Object storage for uploads, rate limiting, observability.
34. ⏳ Deploy (managed Postgres, container platform), IaC.

Legend: ✅ in MVP starter · ⏳ planned
