# Local-First Design, Integrations & Packaging

## Local-first storage

Camelot is designed to run on the DJ's own machine and keep their data there.

- **Metadata only, never audio.** Camelot reads library *metadata* (titles,
  BPM, key, genre, comments, file paths) from exports/databases. It never reads,
  copies, or uploads the audio files themselves.
- **Local database.** By default the app stores everything in SQLite under a
  per-user data directory (`~/.camelot/camelot.db`). No server, account, or
  network is required. Configure with:
  - `DATA_DIR` - where the local db (and future caches) live. Default `~/.camelot`.
  - `DATABASE_URL` - override to point at Postgres (used by Docker) or a custom
    SQLite path. When unset, the SQLite default above is used.
- **Two import paths:**
  - `POST /api/v1/imports` - browser upload of an export file (works anywhere).
  - `POST /api/v1/imports/local` - import directly from a filesystem path on the
    machine running the backend (a Rekordbox XML, a Serato file, or a folder
    containing a `_Serato_` directory). This is the local-first path and avoids
    uploading anything.

## Rekordbox integration

- **Import:** `collection.xml` exports (`File -> Export Collection in xml format`).
  We parse title, artist, album, BPM, key (`Tonality`), genre, year, comments,
  file path, and playlists.
- **Export:** Camelot generates a Rekordbox-importable `DJ_PLAYLISTS` XML
  containing the recommended tracks and a playlist node.
- **Limitation:** Rekordbox imports XML as a read-only *external* collection
  (`rekordbox xml` source in the tree). There is no supported API to write back
  into Rekordbox's own database, so XML is the reliable interchange path.

## Serato integration

Serato uses a tag-based binary format (see [`backend/app/core/serato_format.py`](../backend/app/core/serato_format.py)):
`4-byte tag name + uint32 length + payload`, with UTF-16BE strings.

- **`database V2`** is the metadata catalog: one `otrk` entry per track with
  `pfil` (path), `tsng`, `tart`, `talb`, `tgen`, `tbpm`, `tkey`, `tcmt`, etc.
- **`.crate`** files (in `_Serato_/Subcrates/`) store only an ordered list of
  file paths (`otrk` -> `ptrk`). They reference tracks in the database by path.
- **Import:** point the local importer at the music folder (or `_Serato_`); we
  read `database V2` for metadata and join `Subcrates/*.crate` for playlists. A
  standalone `.crate` upload is detected but warns that it lacks metadata.
- **Export:** Camelot writes a `Camelot ....crate`. Drop it into
  `<music>/_Serato_/Subcrates/` and it appears as a crate on next launch.
- **Limitation:** Serato has no public write API; dropping a `.crate` is the
  standard, reliable way to round-trip a playlist back in.

## Live deck sync (Phase 8)

Camelot can mirror "what's playing" in your DJ software into the booth's decks,
so recommendations track your live mix. The engine is **source-pluggable**: a
`LiveSource.poll()` returns a snapshot of decks (title/artist/bpm/key/playing),
the matcher resolves each to a library track, and `GET /api/v1/live/state`
returns the result. Two sources ship today:

- **Simulator** (`source: "simulator"`) — a zero-dependency auto-DJ that walks
  the library using the recommendation engine. Great for demos and tests; needs
  no DJ hardware or software.
- **Serato live history** (`source: "serato"`) — Camelot reads the newest
  `_Serato_/History/Sessions/*.session` file directly (default
  `~/Music/_Serato_/History/Sessions`, overridable). Serato appends/updates the
  active session as you play, so polling it gives near-real-time deck state with
  **no extra hardware** — just Serato DJ. Each played row (`oent` -> `adat`)
  carries deck number, file path, title, artist, BPM, key, and start/end times
  (field ids reverse-engineered against real sessions; see
  [`serato_history.py`](../backend/app/core/live/sources/serato_history.py)).
  Rows whose end time is unset are treated as on-air; otherwise the most recent
  row per deck is shown. **Tip:** import your Serato library into Camelot
  (`_Serato_` local import) so history rows match by file path.
- **Now-playing file** (`source: "file"`) — Camelot tails a JSON file (default
  `~/.camelot/now_playing.json`) and mirrors it. This is the **integration
  contract** any bridge can target:

  ```json
  {
    "source": "serato",
    "decks": [
      {"deck": 1, "title": "Strobe", "artist": "deadmau5", "bpm": 128.0,
       "key": "8A", "playing": true, "started_at": 1780508821},
      {"deck": 2, "title": "Opus", "artist": "Eric Prydz", "playing": false}
    ]
  }
  ```

  `track_id` may be supplied to bypass fuzzy matching; otherwise tracks are
  resolved by `path` (exact + basename), then normalized title+artist with
  bpm/key tie-breaking. `started_at` (unix seconds the track went on-air) is
  optional and drives the booth's time-remaining countdown.

- **Pushed from the DJ's computer** (`source: "serato_browser"` or `"rekordbox"`) — for
  the online version, and for Rekordbox everywhere. See [`online.md`](online.md).

### Limitations of file-based sync

- **No live/pitched BPM.** Serato history (and this contract) carry the *tagged*
  catalog BPM, not the deck's current pitch-adjusted tempo. True played BPM needs
  real-time deck telemetry (Rekordbox/CDJ **Pro DJ Link**), which is the planned
  bridge. Camelot therefore shows catalog BPM in live mode.
- **Countdown is an estimate.** Time-remaining = track length − (now − start),
  so it assumes the original tempo and a play-from-start; large pitch shifts,
  loops, or cueing mid-track will skew it.

### Bridges (next)

The file contract lets any external bridge feed Camelot without app changes:

- **Rekordbox Pro DJ Link** — listen on the CDJ/Rekordbox network (the
  `prolink`/StagelinQ-style protocol) for real-time deck/track/beat state. This
  is the only real-time signal Rekordbox exposes without a private API, and it
  requires CDJs or Rekordbox in PERFORMANCE mode on the network. Out-of-process
  adapter that writes `now_playing.json` (so it can ship as an optional script
  without adding heavy deps to the core app).

## Desktop packaging (recommendation)

For this phase Camelot runs as a **local web server** (FastAPI + Next.js on
localhost), which is already local-first and the lowest-risk option given the
Python backend.

When packaging as a desktop app later, **Tauri** is recommended over Electron:
it is far lighter (system WebView instead of a bundled Chromium) and ships a
small Rust shell. The Python backend would be packaged as a **PyInstaller
sidecar** that Tauri launches on startup and proxies to. The current clean
separation (pure `core/*`, service-layer ingestion/recommendation/export, a thin
API) keeps that path open without changes to the domain logic.

Alternative: Electron is viable but heavier; the same sidecar approach applies.
