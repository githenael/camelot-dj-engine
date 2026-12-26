"""Runs the helper against an encrypted database built with Rekordbox's schema."""
from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from pyrekordbox import MasterDatabase
from pyrekordbox.masterdb import models as m
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rekordbox_helper as helper  # noqa: E402

NOW = datetime.now(UTC)


def _play(session, id_, content, when, no):
    session.add(m.DjmdSongHistory.create(
        ID=id_, HistoryID="h1", ContentID=content, TrackNo=no, created_at=when, updated_at=when
    ))
    session.commit()


@pytest.fixture
def rekordbox(tmp_path):
    path = tmp_path / "master.db"
    path.touch()
    db = MasterDatabase(path=path)
    for table in m.Base.metadata.tables.values():
        for column in table.columns:
            column.nullable = not column.primary_key  # real files leave most fields empty
    m.Base.metadata.create_all(db.engine)
    with m.RekordboxAgentRegistry.disabled():
        db.session.add_all([
            m.DjmdArtist.create(ID="a1", Name="Bheki Sol"),
            m.DjmdKey.create(ID="k1", ScaleName="Am"),
            m.DjmdGenre.create(ID="g1", Name="3-Step"),
            m.DjmdHistory.create(ID="h1", Name="HISTORY"),
            m.DjmdContent.create(ID="1", Title="Red Earth", ArtistID="a1", KeyID="k1",
                                 GenreID="g1", BPM=11350, Length=300, Commnt="big\x01one",
                                 FolderPath="/Music/red & earth.mp3"),
            m.DjmdContent.create(ID="2", Title="Nine Drums", BPM=12000,
                                 FolderPath="/Music/nine.mp3"),
            m.DjmdContent.create(ID="3", Title="Deleted", rb_local_deleted=1),
        ])
        db.session.commit()
        yield db
    db.close()


class FakeCamelot:
    def __init__(self, fail=0):
        self.sent, self.fail = [], fail

    def send_decks(self, decks):
        if self.fail:
            self.fail -= 1
            raise OSError("no wifi")
        self.sent.append([d["title"] for d in decks])


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch):
    monkeypatch.setattr(helper, "POLL_SECONDS", 0)


def test_file_really_is_encrypted(rekordbox, tmp_path):
    assert not (tmp_path / "master.db").read_bytes().startswith(b"SQLite format 3")


def test_library_export(rekordbox):
    xml, count = helper.library_xml(rekordbox.engine)
    assert count == 2
    first = helper.ET.fromstring(xml).find("COLLECTION/TRACK")
    assert first.get("AverageBpm") == "113.5"
    assert first.get("Tonality") == "Am"
    assert first.get("Location") == "/Music/red & earth.mp3"
    assert first.get("Comments") == "bigone"


def test_yesterdays_set_is_not_now_playing(rekordbox):
    _play(rekordbox.session, "p1", "1", NOW - timedelta(days=1), 1)
    camelot = FakeCamelot()
    helper.follow(rekordbox.engine, camelot, polls=1)
    assert camelot.sent == [[]]


def test_starting_the_helper_mid_track(rekordbox):
    _play(rekordbox.session, "p1", "1", NOW - timedelta(minutes=2), 1)
    camelot = FakeCamelot()
    helper.follow(rekordbox.engine, camelot, polls=1)
    assert camelot.sent == [["Red Earth"]]


def test_reports_each_new_track_once(rekordbox, monkeypatch):
    _play(rekordbox.session, "p1", "1", NOW - timedelta(minutes=2), 1)
    ticks = iter([lambda: None, lambda: _play(rekordbox.session, "p2", "2", NOW, 2),
                  lambda: None])
    monkeypatch.setattr(helper.time, "sleep", lambda _s: next(ticks)())
    camelot = FakeCamelot()
    helper.follow(rekordbox.engine, camelot, polls=4)
    assert camelot.sent == [["Red Earth"], ["Nine Drums"]]


def test_keeps_trying_when_offline(rekordbox):
    _play(rekordbox.session, "p1", "1", NOW, 1)
    camelot = FakeCamelot(fail=2)
    helper.follow(rekordbox.engine, camelot, polls=4)
    assert camelot.sent == [["Red Earth"]]


def test_cannot_write_to_rekordbox(rekordbox):
    rekordbox.close()
    rekordbox.engine.dispose()
    helper.make_read_only(rekordbox.engine)
    with rekordbox.engine.connect() as conn, pytest.raises(Exception, match="readonly"):
        conn.execute(text("DELETE FROM djmdContent"))
    rekordbox.open()
