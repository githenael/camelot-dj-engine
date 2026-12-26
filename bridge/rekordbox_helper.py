# /// script
# requires-python = ">=3.11"
# dependencies = ["pyrekordbox==0.5.0", "certifi"]
# ///
"""Sync Rekordbox with Camelot online while you play.

A web page can't read Rekordbox: its library sits in a protected folder and is
encrypted. This small script runs on the DJ's computer instead. It only ever
reads: the database connection is switched to query-only before the first read.

    uv run rekordbox_helper.py --server https://... --workspace <id from the page>

It sends the library once (titles, artists, tempo, key, genre, file paths; never
audio), then the track Rekordbox most recently added to its play history.

Rekordbox adds a track to its history after it has played for a set time, 60
seconds by default. Lower it in Preferences > Advanced > Browse > Playback time
setting (Rekordbox 6.6.8 or newer) for faster updates.
"""
from __future__ import annotations

import argparse
import json
import logging
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from typing import Any

import certifi
from pyrekordbox import MasterDatabase
from sqlalchemy import event, text
from sqlalchemy.engine import Engine

POLL_SECONDS = 2.0
HEARTBEAT_SECONDS = 10.0
# On start, a track this recent counts as still playing; older history does not.
RECENT = timedelta(minutes=15)

LIBRARY_SQL = """
SELECT c.ID, c.Title, a.Name AS Artist, al.Name AS Album, g.Name AS Genre,
       c.BPM, k.ScaleName, c.Length, c.ReleaseYear, c.Commnt, c.FolderPath
FROM djmdContent c
LEFT JOIN djmdArtist a ON a.ID = c.ArtistID
LEFT JOIN djmdAlbum al ON al.ID = c.AlbumID
LEFT JOIN djmdGenre g ON g.ID = c.GenreID
LEFT JOIN djmdKey k ON k.ID = c.KeyID
WHERE COALESCE(c.rb_local_deleted, 0) = 0
"""

LATEST_SQL = """
SELECT s.ID AS PlayID, s.created_at AS PlayedAt, c.Title, a.Name AS Artist,
       c.BPM, k.ScaleName, c.FolderPath
FROM djmdSongHistory s
JOIN djmdContent c ON c.ID = s.ContentID
LEFT JOIN djmdArtist a ON a.ID = c.ArtistID
LEFT JOIN djmdKey k ON k.ID = c.KeyID
WHERE COALESCE(s.rb_local_deleted, 0) = 0
ORDER BY s.created_at DESC, s.TrackNo DESC
LIMIT 1
"""


def make_read_only(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def _query_only(connection: Any, _record: Any) -> None:
        connection.execute("PRAGMA query_only = ON")


def _bpm(value: int | None) -> float | None:
    return value / 100 if value else None  # stored as hundredths


def library_xml(engine: Engine) -> tuple[bytes, int]:
    """The collection in Rekordbox's own XML export format."""
    root = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
    collection = ET.SubElement(root, "COLLECTION")
    count = 0
    with engine.connect() as conn:
        for row in conn.execute(text(LIBRARY_SQL)).mappings():
            if not row["Title"]:
                continue
            fields = {
                "TrackID": row["ID"],
                "Name": row["Title"],
                "Artist": row["Artist"],
                "Album": row["Album"],
                "Genre": row["Genre"],
                "AverageBpm": _bpm(row["BPM"]),
                "Tonality": row["ScaleName"],
                "TotalTime": row["Length"],
                "Year": row["ReleaseYear"],
                "Comments": row["Commnt"],
                "Location": row["FolderPath"],
            }
            ET.SubElement(
                collection, "TRACK", {k: _clean(v) for k, v in fields.items() if v}
            )
            count += 1
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), count


def _clean(value: Any) -> str:
    """Drop control characters XML can't hold (they turn up in old tags)."""
    return "".join(c for c in str(value) if c >= " " or c in "\t\n")


def latest_play(engine: Engine) -> tuple[str, datetime | None, dict[str, Any]] | None:
    """The newest history entry: (entry id, when it was added, deck payload)."""
    with engine.connect() as conn:
        row = conn.execute(text(LATEST_SQL)).mappings().first()
    if row is None:
        return None
    deck = {
        "deck": 1,  # the history doesn't say which deck
        "title": row["Title"],
        "artist": row["Artist"],
        "bpm": _bpm(row["BPM"]),
        "key": row["ScaleName"],
        "path": row["FolderPath"],
        "playing": True,
    }
    return row["PlayID"], _parse_time(row["PlayedAt"]), deck


def _parse_time(value: str | None) -> datetime | None:
    """Rekordbox writes ``2026-12-26 04:05:06.789 +00:00``."""
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace(" +", "+").replace(" -", "-"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


class Camelot:
    def __init__(self, server: str, workspace: str):
        self.base = server.rstrip("/") + "/api/v1"
        self.workspace = workspace
        self.ssl = ssl.create_default_context(cafile=certifi.where())

    def _post(self, path: str, body: bytes, content_type: str, timeout: float) -> Any:
        request = urllib.request.Request(
            self.base + path,
            data=body,
            headers={"Content-Type": content_type, "X-Camelot-Workspace": self.workspace},
        )
        with urllib.request.urlopen(request, timeout=timeout, context=self.ssl) as res:
            return json.load(res)

    def send_library(self, xml: bytes) -> int:
        boundary = uuid.uuid4().hex
        parts = [
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'
            for name, value in
            (("source", "rekordbox"), ("name", "Rekordbox"), ("replace", "true"))
        ]
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            'filename="rekordbox.xml"\r\nContent-Type: application/xml\r\n\r\n'
        )
        body = "".join(parts).encode() + xml + f"\r\n--{boundary}--\r\n".encode()
        reply = self._post(
            "/imports", body, f"multipart/form-data; boundary={boundary}", timeout=180
        )
        return reply["tracks_imported"]

    def send_decks(self, decks: list[dict[str, Any]]) -> None:
        body = json.dumps({"source": "rekordbox", "decks": decks}).encode()
        self._post("/live/push", body, "application/json", timeout=10)


def follow(engine: Engine, camelot: Camelot, *, polls: int | None = None) -> None:
    """Report each new history entry, plus a sign of life every few seconds."""
    first = latest_play(engine)
    decks: list[dict[str, Any]] = []
    last_id = first[0] if first else None
    if first and first[1] and datetime.now(UTC) - first[1] < RECENT:
        decks = [first[2]]
    last_sent = float("-inf")
    offline = False
    done = 0
    while polls is None or done < polls:
        done += 1
        try:
            latest = latest_play(engine)
        except Exception as exc:  # busy for a moment while Rekordbox writes
            logging.debug("read failed, trying again: %s", exc)
            latest = None
        changed = latest is not None and latest[0] != last_id
        if changed:
            last_id, _, deck = latest
            decks = [deck]
            print(f"Now playing: {deck['artist'] or 'Unknown'} - {deck['title']}")
        if changed or time.monotonic() - last_sent >= HEARTBEAT_SECONDS:
            try:
                camelot.send_decks(decks)
                last_sent = time.monotonic()
                if offline:
                    print("Back online.")
                offline = False
            except OSError as exc:  # includes URLError: keep going through bad wifi
                if not offline:
                    print(f"Can't reach Camelot ({exc}). Still trying.")
                offline = True
                last_sent = float("-inf")
        if polls is None or done < polls:
            time.sleep(POLL_SECONDS)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync Rekordbox with Camelot online.")
    parser.add_argument("--server", required=True, help="Camelot's address, from the page")
    parser.add_argument("--workspace", required=True, help="your workspace id, from the page")
    parser.add_argument("--skip-library", action="store_true", help="don't resend the library")
    args = parser.parse_args()

    logging.getLogger("pyrekordbox").setLevel(logging.ERROR)
    try:
        engine = MasterDatabase().engine
    except (FileNotFoundError, KeyError):
        print("Couldn't find a Rekordbox 6 or 7 library on this computer.", file=sys.stderr)
        return 1
    engine.dispose()  # reopen every connection as read-only
    make_read_only(engine)

    camelot = Camelot(args.server, args.workspace)
    try:
        if not args.skip_library:
            xml, count = library_xml(engine)
            print(f"Sending {count:,} tracks (details only, no audio)...")
            print(f"Camelot has {camelot.send_library(xml):,} tracks.")
        print("Following Rekordbox. Play something; press Ctrl+C to stop.")
        follow(engine, camelot)
    except KeyboardInterrupt:
        print("\nStopped.")
    except urllib.error.HTTPError as exc:
        print(f"Camelot said no ({exc.code}): {exc.read().decode()[:200]}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"Can't reach {args.server}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
