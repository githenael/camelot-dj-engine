# Camelot · DJ Transition Engine

![Demo: picking a track, reading the recommendations, then switching intent to Build energy](docs/demo.gif)
<sub>Recorded with a sample crate of made-up tracks.</sub>

Camelot recommends what to play next from your own DJ library. Import a Rekordbox or Serato export, pick the track that's playing, and it ranks the next five by tempo, harmonic fit on the Camelot wheel, genre and energy, each with a confidence score and a plain-English reason. A live assistant and a set planner build on the same engine, and sets export back to Rekordbox. Built with Python, FastAPI and SQLAlchemy (SQLite locally, PostgreSQL in Docker), a Next.js 14 and TypeScript frontend, and a Tauri desktop app, with pytest running in GitHub Actions CI.

**Try it:** [camelot-dj-engine.vercel.app](https://camelot-dj-engine.vercel.app). It opens with a sample crate, no sign-up needed. To run it on your own computer, see [Quick start](#quick-start-docker).


## Stack

| Layer     | Technology                              |
| --------- | --------------------------------------- |
| Backend   | Python 3.11, FastAPI, SQLAlchemy 2.0    |
| Frontend  | Next.js 14 (App Router), React, TypeScript |
| Database  | PostgreSQL 16                           |
| Infra     | Docker + docker-compose                 |
| Tests     | pytest                                  |

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API + docs: http://localhost:8000/docs

Then open the app, import the sample library at
`backend/tests/fixtures/rekordbox_sample.xml` (or your own export), select a
playing track, and view recommendations.

## Local development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# No database setup needed: defaults to a local SQLite db at ~/.camelot/camelot.db
# Trying the bundled sample library? Its audio files don't exist on your
# machine, so turn off the missing-file check or every track is hidden:
export CHECK_FILE_AVAILABILITY=false
uvicorn app.main:app --reload
# (optional) use Postgres instead:
# export DATABASE_URL=postgresql+psycopg://dj:dj@localhost:5432/dj
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Tests

```bash
cd backend
pip install -r requirements.txt
pytest          # runs against an in-memory SQLite db, no Postgres needed

cd ../bridge    # the Rekordbox helper
pip install -r requirements-dev.txt
pytest          # builds an encrypted database in Rekordbox's format
```

## Three ways to use it

**1. Library: what should I play next?** Pick the track that's playing and get the next five, ranked, each with a confidence score and the reasons (the GIF at the top). Switch the intent (build energy, maintain the vibe, switch genres, cool down) and the ranking changes.

**2. Live assistant: follow along while you DJ.** Connect it to Serato's live history or to Rekordbox, or try the built-in auto-DJ simulator, and it mirrors up to four decks. This works in the online version too: the page follows Serato's history file from the browser, and [a small read-only helper](docs/online.md#live-sync-from-a-web-page) reports what Rekordbox is playing. It mixes toward the blend of what's on the decks (here 123 BPM, 9A, energy 6) and keeps suggesting the next track as you go.

![Live assistant: going live with the simulator, decks filling in, suggestions updating](docs/live.gif)

**3. Set planner: build a set before the gig.** Choose a vibe (tempo preset), a BPM range, a duration and an energy curve (build, peak, wave, cool down, steady). It plans the set with beam search over transitions, shows the energy shape and a flow score, and exports to Rekordbox.

![Set planner: a 60-minute peak-time set with its energy curve, then the track list](docs/planner.gif)

<sub>Recorded with a sample crate of made-up tracks.</sub>

## How recommendations stay fast (and exact)

Scoring every track and sorting is O(n log n) per request, and the old code also capped the pool at the first 500 tracks imported, so a big library could hide the best match. `backend/app/core/recommendation/index.py` replaces that with an index that returns **exactly** the same top 5 as a full scan while scoring about 1–6% of the library:

- **Bucket by key, sort by BPM.** One bucket per Camelot key (24, plus unknown); inside each, tracks sorted by BPM, so any tempo window (including half and double time) is two binary searches.
- **Upper bounds per cell.** For a seed, each (key bucket, BPM band) cell has one harmonic score and a maximum possible BPM score, and energy and genre can't exceed 1, so each cell has a cheap ceiling on any score inside it.
- **Branch and bound with a size-k heap.** Visit cells from the highest ceiling down; stop once the heap's worst score beats the next ceiling. Nothing unvisited can make the top k.
- **Rebuilt only when the library changes.** The index is cached per library and keyed by a change stamp (created time, track count, max id), and cleared on import and delete.

| Library | Full scan | Index | Tracks scored |
| --- | --- | --- | --- |
| 1,000 tracks | 12.8 ms | 1.4 ms | 5.6% |
| 5,000 tracks | 94.6 ms | 3.5 ms | 2.8% |
| 20,000 tracks | 383 ms | 5.5 ms | 1.2% |

Average over 50 random seeds on synthetic libraries. `tests/test_candidate_index.py` checks the index against the full scan on 40 random libraries, weights and intents, including tracks with missing BPM, key, energy or genre.

## Documentation

Project memory (kept in lockstep with the code):

- [`docs/ROADMAP.md`](docs/ROADMAP.md) — phased roadmap + live progress
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — system architecture & clean-architecture layering
- [`docs/DECISIONS.md`](docs/DECISIONS.md) — decision log
- [`docs/BACKLOG.md`](docs/BACKLOG.md) — future ideas / unscheduled tasks

Reference docs:

- [`docs/database-schema.md`](docs/database-schema.md) — schema design
- [`docs/recommendation-algorithm.md`](docs/recommendation-algorithm.md) — scoring model
- [`docs/online.md`](docs/online.md) — the online version: workspaces, live sync, deployment
- [`docs/local-first-and-integrations.md`](docs/local-first-and-integrations.md) — local-first storage, Rekordbox/Serato import+export, packaging

## Project layout

```
dj-transition-engine/
├── backend/      FastAPI app (clean architecture: api → services → repositories → db)
├── frontend/     Next.js + TypeScript UI
├── bridge/       Rekordbox helper that runs on the DJ's computer
├── docs/         Architecture, schema, algorithm, roadmap
└── docker-compose.yml
```
