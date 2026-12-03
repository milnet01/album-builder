"""Smart playlists in the Playlists list - Spec 31 §4.5 (TC-31-11)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLineEdit

from album_builder.domain.library import Library
from album_builder.domain.play_history import SongStats
from album_builder.domain.playlist import Playlist
from album_builder.domain.smart_playlist import Field, Op, Order, Rule, SmartPlaylist
from album_builder.domain.track import Track
from album_builder.persistence.play_history_io import save_history
from album_builder.persistence.smart_playlist_io import smart_playlists_path
from album_builder.services.play_history import PlayHistory
from album_builder.services.player import Player
from album_builder.services.smart_playlist_store import SmartPlaylistStore
from album_builder.ui.playlists_pane import PlaylistsPane
from album_builder.ui.theme import Glyphs

ICON = Glyphs.AUTO_LIST
ID_SIGNALS = (
    "play_requested",
    "rename_committed",
    "delete_requested",
    "move_track_requested",
    "remove_track_requested",
)
SMART_SIGNALS = (
    "create_smart_requested",
    "edit_smart_requested",
    "rename_smart_committed",
    "delete_smart_requested",
)


def _track(path: Path) -> Track:
    return Track(
        path=path, title=path.stem, artist="A", album_artist="A", composer="",
        album="", comment="", lyrics_text=None, cover_data=None, cover_mime=None,
        duration_seconds=100.0, file_size_bytes=1, is_missing=False,
    )


@pytest.fixture
def setup(qtbot, tmp_path: Path):
    music = tmp_path / "music"
    tracks = [_track(music / f"{n}.mp3") for n in ("alpha", "beta", "gamma")]
    world = SimpleNamespace(lib=Library(folder=music, tracks=tracks))
    watcher = SimpleNamespace(library=lambda: world.lib)
    root = tmp_path / "root"
    save_history(root, {"gamma.mp3": SongStats(favourited=datetime(2026, 1, 1, tzinfo=UTC))})
    path = smart_playlists_path(root)
    path.write_text(json.dumps({"schema_version": 1, "smart_playlists": [
        {"id": "loved", "name": "Loved", "match": "all", "limit": None,
         "order": {"by": "title", "descending": False},
         "rules": [{"field": "favourite", "op": "is", "value": True}]},
        {"id": "bad", "name": "Broken", "match": "maybe"},
    ]}))
    history = PlayHistory(root, Player(), watcher)
    store = SmartPlaylistStore(root, watcher, history)
    pane = PlaylistsPane()
    qtbot.addWidget(pane)
    pane.set_library(world.lib)
    pane.set_playlists([Playlist(id="p1", name="Mine", track_paths=[tracks[0].path])])
    pane.set_play_history(history)
    pane.set_smart_store(store)
    fired: list[tuple] = []
    for name in ID_SIGNALS + SMART_SIGNALS:
        getattr(pane, name).connect(lambda *a, n=name: fired.append((n, *a)))
    return SimpleNamespace(pane=pane, history=history, store=store, tracks=tracks,
                           world=world, fired=fired)


def _names(pane: PlaylistsPane) -> list[str]:
    return [pane.playlists_list.item(i).text() for i in range(pane.playlists_list.count())]


def _shown(pane: PlaylistsPane) -> list[str]:
    return [pane.tracks_list.item(i).text() for i in range(pane.tracks_list.count())]


# Spec: TC-31-11
def test_rows_sit_between_built_ins_and_playlists(setup) -> None:
    assert _names(setup.pane) == [
        f"{ICON} Favourites", f"{ICON} Recently played", f"{ICON} Most played",
        f"{ICON} Loved", f"{ICON} Broken", "Mine",
    ]


# Spec: TC-31-11
def test_readable_smart_row(setup, qtbot) -> None:
    pane, fired, tracks = setup.pane, setup.fired, setup.tracks
    pane.playlists_list.setCurrentRow(3)
    assert pane.current_playlist_id() is None
    assert pane.current_smart_list() is None
    assert pane.current_smart_id() == "loved"
    assert _shown(pane) == ["gamma"]
    pane.tracks_list.setCurrentRow(0)
    assert not pane.btn_track_up.isEnabled()
    assert not pane.btn_track_down.isEnabled()
    assert not pane.btn_track_remove.isEnabled()
    assert pane.btn_edit_rules.isEnabled()
    assert pane.btn_delete.isEnabled()
    assert pane.btn_play.isEnabled()
    assert pane.btn_new_smart.isEnabled()

    # History changes refresh the shown songs.
    setup.history.set_favourite(tracks[0], True)
    assert _shown(pane) == ["alpha", "gamma"]

    # Play works the songs out again: a library change with no signal counts.
    setup.world.lib = Library(folder=setup.world.lib.folder, tracks=[tracks[2]])
    with qtbot.waitSignal(pane.smart_play_requested, timeout=500) as blocker:
        pane.btn_play.click()
    assert blocker.args[0] == [tracks[2]]
    assert _shown(pane) == ["gamma"]

    # Inline rename starts from the name without the glyph and emits without it.
    item = pane.playlists_list.item(3)
    editor = QLineEdit()
    index = pane.playlists_list.indexFromItem(item)
    pane.playlists_list.itemDelegate().setEditorData(editor, index)
    assert editor.text() == "Loved"
    item.setText("Adored")

    pane.btn_edit_rules.click()
    pane.btn_delete.click()
    pane.btn_new_smart.click()
    pane._on_move_track(-1)
    pane._on_remove_track()
    assert fired == [
        ("rename_smart_committed", "loved", "Adored"),
        ("edit_smart_requested", "loved"),
        ("delete_smart_requested", "loved"),
        ("create_smart_requested",),
    ]


# Spec: TC-31-11
def test_unreadable_row(setup) -> None:
    pane, fired = setup.pane, setup.fired
    pane.playlists_list.setCurrentRow(4)
    item = pane.playlists_list.item(4)
    assert item.toolTip() == "This smart playlist can't be read by this version"
    assert not item.flags() & Qt.ItemFlag.ItemIsEditable
    assert _shown(pane) == []
    assert pane.btn_delete.isEnabled()
    assert not pane.btn_play.isEnabled()
    assert not pane.btn_edit_rules.isEnabled()
    pane.btn_delete.click()
    assert fired == [("delete_smart_requested", pane.current_smart_id())]


# Spec: TC-31-11
def test_store_change_rerenders_and_keeps_selection(setup) -> None:
    pane = setup.pane
    pane.playlists_list.setCurrentRow(3)
    setup.store.create(SmartPlaylist("new", "Fresh", True, (Rule(Field.PLAYS, Op.IS, 0),),
                                     Order(Field.TITLE), None))
    assert _names(pane)[5] == f"{ICON} Fresh"
    assert pane.current_smart_id() == "loved"
    # The ordinary playlist row still works after the smart rows.
    pane.playlists_list.setCurrentRow(6)
    assert pane.current_playlist_id() == "p1"
    pane.btn_play.click()
    assert setup.fired == [("play_requested", "p1")]
