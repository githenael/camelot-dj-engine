# Camelot · DJ Transition Engine

![Camelot recommending the next tracks after an afro-house song, with confidence scores and reasons](docs/screenshot.png)
<sub>Screenshot uses a sample crate of made-up tracks.</sub>

Camelot recommends what to play next from your own DJ library. Import a Rekordbox or Serato export, pick the track that's playing, and it ranks the next five by tempo, harmonic fit on the Camelot wheel, genre and energy, each with a confidence score and a plain-English reason. A live assistant and a set planner build on the same engine, and sets export back to Rekordbox. Built with Python, FastAPI and SQLAlchemy (SQLite locally, PostgreSQL in Docker), a Next.js 14 and TypeScript frontend, and a Tauri desktop app, with pytest running in GitHub Actions CI.

**Try it:** there's no hosted demo yet. See [Quick start](#quick-start-docker) to run it locally in one command.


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
