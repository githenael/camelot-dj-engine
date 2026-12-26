# Database Schema

PostgreSQL. Designed to model a DJ library (a set of tracks) and its playlists,
with the normalized fields the recommendation engine needs.

## Entity-relationship diagram

```
┌────────────────┐        ┌────────────────────┐        ┌────────────────┐
│   libraries    │ 1    ∞ │       tracks        │ ∞    ∞ │   playlists    │
├────────────────┤────────├────────────────────┤        ├────────────────┤
│ id (PK)        │        │ id (PK)             │        │ id (PK)        │
│ name           │        │ library_id (FK)     │        │ library_id (FK)│
│ source         │        │ title               │        │ name           │
│ created_at     │        │ artist              │        │ created_at     │
└────────────────┘        │ album               │        └───────┬────────┘
                          │ genre               │                │
                          │ bpm                 │     ┌──────────┴──────────┐
                          │ musical_key (raw)   │     │  playlist_tracks    │
                          │ camelot             │     ├─────────────────────┤
                          │ energy (1..10)      │     │ playlist_id (FK,PK) │
                          │ duration_seconds    │     │ track_id   (FK,PK)  │
                          │ year                │     │ position            │
                          │ source_track_id     │     └─────────────────────┘
                          │ file_path           │
                          │ created_at          │
                          └─────────────────────┘
```

## Tables

### `libraries`
A single import = one library. Lets a user keep multiple exports separate.

| Column      | Type          | Notes                                  |
| ----------- | ------------- | -------------------------------------- |
| id          | SERIAL PK     |                                        |
| name        | TEXT NOT NULL | e.g. "My Rekordbox 2024-06"            |
| source      | TEXT NOT NULL | `rekordbox` \| `serato`                |
| workspace   | TEXT NOT NULL | `local`, or a visitor's random id online  |
| created_at  | TIMESTAMPTZ   | default now()                          |

### `tracks`
The core entity. Raw metadata + **normalized** fields used by the engine.

| Column           | Type             | Notes                                                       |
| ---------------- | ---------------- | ----------------------------------------------------------- |
| id               | SERIAL PK        |                                                             |
| library_id       | INT FK → libraries(id) ON DELETE CASCADE |                                 |
| title            | TEXT NOT NULL    |                                                             |
| artist           | TEXT             |                                                             |
| album            | TEXT             |                                                             |
| genre            | TEXT             | nullable; used for genre similarity                         |
| bpm              | NUMERIC(6,2)     | nullable; tempo                                             |
| musical_key      | TEXT             | raw key as exported (e.g. "Am", "8A", "F#min")              |
| camelot          | TEXT             | normalized Camelot code (e.g. "8A"); nullable if unparsable |
| energy           | SMALLINT         | 1..10; parsed or derived proxy                              |
| duration_seconds | INT              | nullable                                                    |
| year             | INT              | nullable                                                    |
| source_track_id  | TEXT             | original id from export, for idempotent re-import           |
| file_path        | TEXT             | original location string                                    |
| created_at       | TIMESTAMPTZ      | default now()                                               |

Indexes (recommendation queries filter/sort on these):
- `ix_tracks_library_id`
- `ix_tracks_bpm`
- `ix_tracks_camelot`
- `ix_tracks_genre`
- unique `(library_id, source_track_id)` for idempotent imports.

### `playlists`
| Column      | Type        | Notes                       |
| ----------- | ----------- | --------------------------- |
| id          | SERIAL PK   |                             |
| library_id  | INT FK      | ON DELETE CASCADE           |
| name        | TEXT NOT NULL|                            |
| created_at  | TIMESTAMPTZ |                             |

### `playlist_tracks` (join table, ordered)
| Column      | Type        | Notes                       |
| ----------- | ----------- | --------------------------- |
| playlist_id | INT FK PK   | ON DELETE CASCADE           |
| track_id    | INT FK PK   | ON DELETE CASCADE           |
| position    | INT         | order within playlist       |

## Design notes

- **Raw + normalized keys.** We persist both `musical_key` (exactly as exported)
  and `camelot` (normalized). This keeps provenance while letting the engine work
  on a single canonical representation.
- **Energy is always populated.** If the export provides energy/rating we use it;
  otherwise we derive a 1–10 proxy (see the algorithm doc) so progression scoring
  always has a value.
- **Idempotent imports** via `(library_id, source_track_id)` uniqueness — re-importing
  updates rather than duplicates.
- **MVP migrations:** schema is created with SQLAlchemy `create_all` on startup.
  The roadmap upgrades this to Alembic migrations for production.
