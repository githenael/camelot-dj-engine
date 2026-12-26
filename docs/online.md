# Camelot online

Live at [camelot-dj-engine.vercel.app](https://camelot-dj-engine.vercel.app).

The same app, shared by many visitors. Set `HOSTED=true` on the backend and:

- **Every visitor gets a private workspace.** The browser makes a random 192-bit id,
  keeps it in `localStorage` and sends it as the `X-Camelot-Workspace` header.
  `TrackRepository` limits every query to that workspace, so guessing a library or
  track number gets a 404. There are no accounts; clearing the browser's storage
  loses access.
- **The server's own disk is off limits.** Local-path import and the two live sources
  that read files are refused.
- **It starts with a sample crate** of made-up tracks, so there's something to try.
- **It cleans up.** Libraries are deleted after 30 days. Uploads are capped at 60 MB
  and six libraries per workspace.

## Live sync from a web page

| | Serato | Rekordbox 6 and 7 |
| --- | --- | --- |
| What runs on the DJ's computer | Nothing extra: the page itself | `bridge/rekordbox_helper.py` |
| How it knows what's playing | Reads the newest file in `_Serato_/History/Sessions` | Reads the play history in Rekordbox's database |
| Needs | Chrome or Edge on the DJ's computer | [uv](https://docs.astral.sh/uv/), a terminal left open |
| Delay after the software records a track | About 2 seconds | About 2 to 5 seconds |
| When the software records a track | When it writes its history file | After the track has played for the "Playback time setting" (60 seconds unless changed) |
| Knows the deck | Yes | No, shown on deck 1 |

**Serato.** The DJ picks their `_Serato_` folder once per visit (File System Access API,
read-only). The page uploads `database V2` as the library, then checks the history
folder every 2 seconds and sends the current session file only when it has changed.
The backend reads it with the same parser the desktop app uses. The check runs on a
worker's timer, because Chrome slows a hidden page's own timers to one a minute and
Serato normally covers the browser.

**Rekordbox.** Its library is encrypted and lives in a folder browsers refuse to open,
so a page can't read it. The helper opens it with
[pyrekordbox](https://github.com/dylanljones/pyrekordbox), switches the connection to
query-only, sends the library, then sends each new history entry and a sign of life
every 10 seconds.

Neither route sees faders, tempo changes or position, so the tempo shown is the
track's own.

## Running it

Backend (Railway, or anything that runs a Dockerfile), root directory `backend`:

| Variable | Value |
| --- | --- |
| `HOSTED` | `true` |
| `DATABASE_URL` | the PostgreSQL address; `${{Postgres.DATABASE_URL}}` on Railway |
| `CORS_ORIGINS` | the site's address, such as `https://example.vercel.app` |

Keep it to **one replica**: live sessions are held in memory. A restart drops them, and
the page or helper picks up again within a few seconds.

Frontend (Vercel), root directory `frontend`:

| Variable | Value |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | the backend's address, with `https://` |
