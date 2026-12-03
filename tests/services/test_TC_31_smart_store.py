"""SmartPlaylistStore - Spec 31 §4.4 (TC-31-08, 09, 10).

The library and the history are stubs: the store only calls `library()` and
`stats_for()`.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from album_builder.domain.library import Library
from album_builder.domain.play_history import SongStats
from album_builder.domain.smart_playlist import (
    Field,
    Op,
    Order,
    Rule,
    SmartPlaylist,
    UnreadableSmartPlaylist,
)
from album_builder.domain.track import Track
from album_builder.persistence.smart_playlist_io import smart_playlists_path
from album_builder.services.smart_playlist_store import SmartPlaylistStore

HEARTED = SongStats(plays=1, favourited=datetime.now(UTC))


def _track(path: Path) -> Track:
    return Track(
        path=path, title=path.stem, artist="A", album_artist="A", composer="",
        album="", comment="", lyrics_text=None, cover_data=None, cover_mime=None,
        duration_seconds=100.0, file_size_bytes=1, is_missing=False,
    )


class _World:
    """A stub library and history that tests can change between calls."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.tracks: list[Track] = []
        self.stats: dict[Path, SongStats] = {}
        self.watcher = SimpleNamespace(library=self._library)
        self.history = SimpleNamespace(stats_for=lambda t: self.stats.get(t.path, SongStats()))

    def _library(self) -> Library:
        return Library(folder=self.folder, tracks=list(self.tracks))


@pytest.fixture
def world(tmp_path: Path) -> _World:
    return _World(tmp_path / "Tracks")


def _store(root: Path, world: _World) -> SmartPlaylistStore:
    return SmartPlaylistStore(root, world.watcher, world.history)


def _write(root: Path, text: str) -> Path:
    path = smart_playlists_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


FAVS = SmartPlaylist("fav1", "Hearts", True, (Rule(Field.FAVOURITE, Op.IS, True),),
                     Order(Field.TITLE), None)


# Spec: TC-31-08
def test_corrupt(qapp, tmp_path: Path, world: _World) -> None:
    path = _write(tmp_path, "{not json")
    store = _store(tmp_path, world)
    assert store.load_failed
    store.create(FAVS)
    store.flush()
    assert path.with_name("smart_playlists.json.corrupt.bak").read_text() == "{not json"
    assert [p.id for p in store.playlists()] == ["fav1"]


# Spec: TC-31-08
def test_too_new(qapp, tmp_path: Path, world: _World) -> None:
    newer = json.dumps({"schema_version": 99, "smart_playlists": []})
    path = _write(tmp_path, newer)
    store = _store(tmp_path, world)
    assert store.read_only
    store.create(FAVS)
    store.update(replace(FAVS, name="Edited"))
    store.flush()
    assert path.read_text() == newer


# Spec: TC-31-09
def test_starters(qapp, tmp_path: Path, world: _World) -> None:
    store = _store(tmp_path, world)
    pls = store.playlists()
    assert [p.name for p in pls] == ["Never played", "Recently added"]
    never, recent = pls
    assert never.match_all and never.limit is None
    assert never.rules == (Rule(Field.PLAYS, Op.IS, 0),)
    assert never.order == Order(Field.TITLE)
    assert recent.match_all and recent.limit is None
    assert recent.rules == (Rule(Field.DATE_ADDED, Op.IN_LAST_DAYS, 30),)
    assert recent.order == Order(Field.DATE_ADDED, descending=True)
    store.flush()
    names = [e["name"] for e in json.loads(smart_playlists_path(tmp_path).read_text())
             ["smart_playlists"]]
    assert names == ["Never played", "Recently added"]

    empty_root = tmp_path / "empty"
    _write(empty_root, json.dumps({"schema_version": 1, "smart_playlists": []}))
    assert _store(empty_root, world).playlists() == []

    corrupt_root = tmp_path / "corrupt"
    _write(corrupt_root, "{")
    assert _store(corrupt_root, world).playlists() == []


# Spec: TC-31-10
def test_songs(qapp, tmp_path: Path, world: _World) -> None:
    _write(tmp_path, json.dumps({"schema_version": 1, "smart_playlists": [
        {"id": "fav1", "name": "Hearts", "match": "all", "limit": None,
         "order": {"by": "title", "descending": False},
         "rules": [{"field": "favourite", "op": "is", "value": True}]},
        {"id": "bad", "name": "Bad", "match": "maybe"},
    ]}))
    a, b = _track(world.folder / "a.mp3"), _track(world.folder / "b.mp3")
    world.tracks = [a, b]
    store = _store(tmp_path, world)
    assert store.songs("fav1") == []

    world.stats[b.path] = HEARTED  # history changes: the next call sees it
    assert store.songs("fav1") == [b]

    world.tracks = [a]  # b leaves the library
    assert store.songs("fav1") == []

    bad = store.playlists()[1]
    assert isinstance(bad, UnreadableSmartPlaylist)
    assert store.songs(bad.id) == []


# Spec: TC-31-10
def test_edits(qapp, tmp_path: Path, world: _World, qtbot) -> None:
    _write(tmp_path, json.dumps({"schema_version": 1, "smart_playlists": [
        {"id": "bad", "name": "Bad", "match": "maybe"}]}))
    store = _store(tmp_path, world)
    bad_id = store.playlists()[0].id
    with qtbot.waitSignal(store.changed):
        store.create(FAVS)
    store.rename("fav1", "  Loved  ")
    assert store.playlists()[1].name == "Loved"
    with pytest.raises(ValueError):
        store.rename("fav1", "   ")
    with pytest.raises(ValueError):
        store.rename(bad_id, "x")
    with pytest.raises(ValueError):
        store.update(SmartPlaylist(bad_id, "x", True, (), Order(Field.TITLE), None))
    store.delete(bad_id)
    store.flush()
    saved = json.loads(smart_playlists_path(tmp_path).read_text())["smart_playlists"]
    assert [e["id"] for e in saved] == ["fav1"]
