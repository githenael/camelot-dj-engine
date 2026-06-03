# DJ Transition Intelligence Engine

Discover high-quality song transitions from your local DJ library. Import a
Rekordbox or Serato export, pick the track that's currently playing, and the
engine recommends the next 5 songs ranked by **BPM compatibility**, **harmonic
mixing (Camelot wheel)**, **genre similarity**, and **energy progression** —
each with a confidence score and a human-readable explanation.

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
```

## Documentation

Project memory (kept in lockstep with the code):

- [`docs/ROADMAP.md`](docs/ROADMAP.md) — phased roadmap + live progress
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — system architecture & clean-architecture layering
- [`docs/DECISIONS.md`](docs/DECISIONS.md) — decision log
- [`docs/BACKLOG.md`](docs/BACKLOG.md) — future ideas / unscheduled tasks

Reference docs:

- [`docs/database-schema.md`](docs/database-schema.md) — schema design
- [`docs/recommendation-algorithm.md`](docs/recommendation-algorithm.md) — scoring model
- [`docs/local-first-and-integrations.md`](docs/local-first-and-integrations.md) — local-first storage, Rekordbox/Serato import+export, packaging

## Project layout

```
dj-transition-engine/
├── backend/      FastAPI app (clean architecture: api → services → repositories → db)
├── frontend/     Next.js + TypeScript UI
├── docs/         Architecture, schema, algorithm, roadmap
└── docker-compose.yml
```
