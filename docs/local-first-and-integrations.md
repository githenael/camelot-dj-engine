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
