# System Architecture

## 1. High-level overview

```
┌──────────────────────────────────────────────────────────────┐
│                        Browser (DJ)                            │
│   Next.js + React + TypeScript                                 │
│   - Import panel (upload CSV/XML)                              │
│   - "Now playing" track picker                                 │
│   - Recommendation list (score + explanation)                 │
└───────────────────────────────┬──────────────────────────────┘
                                 │ HTTPS / JSON (REST)
                                 ▼
┌──────────────────────────────────────────────────────────────┐
│                     FastAPI backend                            │
│                                                                │
│   API layer        app/api/v1/endpoints/*                      │
│      │   (HTTP, validation, dependency injection)              │
│      ▼                                                         │
│   Service layer    app/services/*                              │
│      │   ingestion, parsers, recommendation engine            │
│      ▼                                                         │
│   Repository layer app/repositories/*                          │
│      │   (data access, query composition)                     │
│      ▼                                                         │
│   Persistence      app/models/* (SQLAlchemy ORM)              │
└───────────────────────────────┬──────────────────────────────┘
                                 │ SQL
                                 ▼
┌──────────────────────────────────────────────────────────────┐
│                       PostgreSQL                               │
│   libraries, tracks, playlists, playlist_tracks                │
└──────────────────────────────────────────────────────────────┘
```

## 2. Clean architecture layering

The backend follows a dependency rule: **outer layers depend on inner layers,
never the reverse.** Domain/business logic does not know about FastAPI or SQL.

| Layer            | Package                 | Responsibility                                          | Depends on        |
| ---------------- | ----------------------- | ------------------------------------------------------- | ----------------- |
| **API**          | `app/api`               | HTTP routing, request/response (de)serialization, auth  | services, schemas |
| **Schemas (DTO)**| `app/schemas`           | Pydantic request/response contracts                     | —                 |
| **Services**     | `app/services`          | Use-cases: parsing, ingestion, recommendation scoring   | repositories, core|
| **Core/domain**  | `app/core`              | Pure music-theory logic (Camelot wheel, scoring math)   | — (no I/O)        |
| **Repositories** | `app/repositories`      | Data access; the only place that builds queries         | models, db        |
| **Models**       | `app/models`            | SQLAlchemy ORM mappings                                 | db                |
| **Infra**        | `app/db`, `app/core/config` | Engine/session, settings                            | —                 |

Key consequence: the recommendation engine in `app/core/recommendation` is
**pure functions over plain dataclasses**, so it is trivially unit-testable
without a database or web server.

## 3. Request flow examples

### Import a library
1. `POST /api/v1/imports` with a multipart file + `source` (`rekordbox`/`serato`).
2. `imports` endpoint streams the file to the `IngestionService`.
3. `IngestionService` picks a parser (`RekordboxParser` / `SeratoParser`) by
   sniffing the format, yields `ParsedTrack` domain objects.
4. Parsed tracks are normalized (key → Camelot, BPM float, energy proxy) and
   persisted in bulk via `TrackRepository`.
5. Endpoint returns an import summary (counts, skipped rows, warnings).

### Get recommendations
1. `GET /api/v1/recommendations/{track_id}?limit=5`.
2. Endpoint loads the seed track + candidate pool via `TrackRepository`.
3. `RecommendationService` converts ORM rows to domain `TrackFeatures`.
4. `app/core/recommendation.recommend()` scores every candidate and returns the
   top N with component breakdowns + explanations.
5. Endpoint serializes to `RecommendationResponse`.

## 4. Why these boundaries

- **Testability** — pure scoring core has no I/O; parsers are tested on fixtures.
- **Swappability** — add a new library format by adding a parser; add a new
  scoring signal by adding a component function. No API or DB changes required.
- **Production readiness** — clear seams for caching, async workers (large
  imports), and auth/multi-user later.

## 5. Cross-cutting concerns

- **Config** via `pydantic-settings` (`app/core/config.py`), 12-factor env vars.
- **Errors** mapped to HTTP problem responses in the API layer.
- **Sessions** are per-request (`get_db` dependency), committed by the service.
- **CORS** configured for the Next.js origin.
