"""MainWindow and smart playlists - Spec 31 §3, §4.4, §4.5 (TC-31-13, TC-31-11).

The `main_window` fixture (ui/conftest.py) builds a real offscreen MainWindow
with no smart_playlists.json, so the store starts with the two starters.
"""

from __future__ import annotations

from dataclasses import replace
from typing import ClassVar

import pytest
from PyQt6.QtWidgets import QDialog, QMessageBox

from album_builder.domain.smart_playlist import Field, Op, Order, Rule, SmartPlaylist
from album_builder.ui import main_window as main_window_module

LOVED = SmartPlaylist("loved", "Loved songs", True, (Rule(Field.FAVOURITE, Op.IS, True),),
                      Order(Field.TITLE), None)


@pytest.fixture(autouse=True)
def _flush_writes(main_window):
    yield
    main_window._playlist_store.flush()
    main_window._smart_store.flush()


def _menu_entries(pane) -> list[str]:
    menu = pane._build_context_menu(pane._proxy.index(0, 0))
    add_action = next(a for a in menu.actions() if a.text() == "Add to playlist")
    return [a.text() for a in add_action.menu().actions()]


# Spec: TC-31-13
def test_add_menus_never_list_smart_playlists(main_window) -> None:
    win = main_window
    win._smart_store.create(LOVED)
    win._playlist_store.create("Road trip")
    assert [p.name for p in win._smart_store.playlists()] == [
        "Never played", "Recently added", "Loved songs"]
    for pane in win._library_panes:
        assert _menu_entries(pane) == ["New playlist...", "Road trip"]


class _FakeDialog:
    """Stands in for SmartPlaylistDialog: accepts with a fixed result."""

    result: ClassVar[SmartPlaylist] = LOVED
    opened_with: ClassVar[list] = []

    def __init__(self, existing, count, parent=None) -> None:
        _FakeDialog.opened_with.append((existing, count(LOVED)))

    def exec(self) -> int:
        return QDialog.DialogCode.Accepted

    def result_playlist(self) -> SmartPlaylist:
        return _FakeDialog.result


# Spec: TC-31-11
def test_main_window_wiring(main_window, monkeypatch) -> None:
    win, pane = main_window, main_window.playlists_pane
    monkeypatch.setattr(main_window_module, "SmartPlaylistDialog", _FakeDialog)
    _FakeDialog.opened_with = []

    pane.create_smart_requested.emit()
    assert win._smart_store.playlists()[-1] == LOVED
    assert _FakeDialog.opened_with == [(None, 0)]  # the library holds no hearted song

    _FakeDialog.result = replace(LOVED, name="Hearts")
    pane.edit_smart_requested.emit("loved")
    assert _FakeDialog.opened_with[-1][0] == LOVED
    assert win._smart_store.playlists()[-1].name == "Hearts"

    pane.rename_smart_committed.emit("loved", "  Kept  ")
    assert win._smart_store.playlists()[-1].name == "Kept"
    pane.rename_smart_committed.emit("loved", "   ")  # rejected: re-rendered, not raised
    assert win._smart_store.playlists()[-1].name == "Kept"

    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    monkeypatch.setattr(QMessageBox, "clickedButton",
                        lambda self: self.button(QMessageBox.StandardButton.Cancel))
    pane.delete_smart_requested.emit("loved")  # Cancel: kept
    assert win._smart_store.playlists()[-1].id == "loved"
    monkeypatch.setattr(QMessageBox, "clickedButton",
                        lambda self: next(b for b in self.buttons() if b.text() == "Delete"))
    pane.delete_smart_requested.emit("loved")
    assert all(p.id != "loved" for p in win._smart_store.playlists())
