"""Spec 30 §4.3 - swapping between the full window and the mini player
(TC-30-03, TC-30-12)."""

from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QSystemTrayIcon

import album_builder.ui.main_window as main_window_mod
import album_builder.ui.tray as tray_mod
from album_builder.persistence.state_io import AppState, load_state
from album_builder.services.album_store import AlbumStore
from album_builder.services.library_watcher import LibraryWatcher
from album_builder.ui.main_window import MainWindow
from album_builder.ui.mini_player import SWAP_SHORTCUT


class FakePlacement:
    """Records what MainWindow asks for; answers read_position from a list."""

    blocks = False

    def __init__(self, supported: bool = True, answers=()) -> None:
        self.supported = supported
        self.applied: list[tuple] = []
        self.answers = list(answers)

    def apply(self, window, *, x, y, on_top) -> None:
        self.applied.append((x, y, on_top))

    def read_position(self, window):
        return self.answers.pop(0) if self.answers else None


def make_window(qtbot, tracks_dir: Path, root: Path, state: AppState, placement) -> MainWindow:
    win = MainWindow(
        AlbumStore(root / "Albums"), LibraryWatcher(tracks_dir), state, root,
        placement=placement,
    )
    qtbot.addWidget(win)
    qtbot.addWidget(win._mini)
    return win


@pytest.fixture
def win(qtbot, tracks_dir: Path, tmp_path: Path, monkeypatch) -> MainWindow:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    w = make_window(qtbot, tracks_dir, tmp_path, AppState(), FakePlacement())
    w.show_initial()
    return w


# Spec: TC-30-03
def test_swap(win: MainWindow, qtbot) -> None:
    assert win.isVisible() and not win._mini.isVisible()
    win.enter_mini()
    assert win._mini.isVisible() and not win.isVisible()
    win.leave_mini()
    qtbot.waitUntil(win.isVisible, timeout=2000)
    assert not win._mini.isVisible()
    # Entering twice, or leaving when not in mini mode, never shows both.
    win.enter_mini()
    win.enter_mini()
    assert win._mini.isVisible() and not win.isVisible()
    win.leave_mini()
    win.leave_mini()
    assert win.isVisible() and not win._mini.isVisible()


# Spec: TC-30-03
def test_enter_from_button_menu_and_shortcut(win: MainWindow) -> None:
    win.now_playing_pane.transport.btn_mini.click()
    assert win._mini.isVisible() and not win.isVisible()
    win.leave_mini()
    win._mini_action.trigger()
    assert win._mini.isVisible() and not win.isVisible()
    assert win._mini_action.shortcut().toString() == "Ctrl+Shift+M"


# Spec: TC-30-03
@pytest.mark.parametrize("in_search", [False, True])
def test_pressing_the_shortcut_enters_mini(win: MainWindow, qtbot, in_search: bool) -> None:
    # Shortcuts only fire in the active window.
    win.activateWindow()
    qtbot.waitUntil(win.isActiveWindow, timeout=2000)
    if in_search:
        win._focus_search()
    QTest.keyClick(
        win.focusWidget() or win, Qt.Key.Key_M,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier,
    )
    assert win._mini.isVisible() and not win.isVisible()


# Spec: TC-30-03
def test_pressing_the_shortcut_in_mini_returns_to_full(win: MainWindow, qtbot) -> None:
    win.enter_mini()
    win._mini.activateWindow()
    qtbot.waitUntil(win._mini.isActiveWindow, timeout=2000)
    QTest.keyClick(
        win._mini.focusWidget() or win._mini, Qt.Key.Key_M,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier,
    )
    qtbot.waitUntil(win.isVisible, timeout=2000)
    assert not win._mini.isVisible()


# Spec: TC-30-03
def test_help_lists_the_shortcut(win: MainWindow, monkeypatch) -> None:
    shown: list[str] = []
    monkeypatch.setattr(
        main_window_mod.QMessageBox, "information",
        staticmethod(lambda _parent, _title, text: shown.append(text)),
    )
    win._show_help()
    assert SWAP_SHORTCUT in shown[0]


# Spec: TC-30-16
def test_a_squashed_full_window_recovers_and_is_not_saved(
    win: MainWindow, qtbot, tmp_path: Path, monkeypatch,
) -> None:
    win.enter_mini()
    win.leave_mini()
    qtbot.waitUntil(win.isVisible, timeout=2000)
    full = win.size()
    squashed_heights: list[int] = []
    saved_heights: list[int] = []
    recover = win._unsquash

    def save_while_squashed_then_recover() -> None:
        squashed_heights.append(win.height())
        win._save_state_now()
        saved_heights.append(load_state(tmp_path).window.height)
        recover()

    monkeypatch.setattr(win, "_unsquash", save_while_squashed_then_recover)
    # Another program's window script goes past the minimum size, and does it
    # again when the app corrects it. The QWindow skips the widget's minimum.
    for times in (1, 2, 3):
        win.windowHandle().resize(full.width(), 80)
        qtbot.waitUntil(
            lambda n=times: len(saved_heights) == n and win.size() == full, timeout=2000,
        )
    assert max(squashed_heights) < full.height()
    assert saved_heights == [full.height()] * 3


# Spec: TC-30-12
def test_active_surface(qtbot, tracks_dir: Path, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setattr(
        QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: True),
    )
    raised: list = []
    monkeypatch.setattr(main_window_mod, "bring_to_front", raised.append)
    monkeypatch.setattr(tray_mod, "bring_to_front", raised.append)
    win = make_window(qtbot, tracks_dir, tmp_path, AppState(), FakePlacement())
    win.show_initial()
    assert win.active_surface() is win

    win.enter_mini()
    assert win.active_surface() is win._mini
    win._raise_active()  # the MPRIS Raise() callback
    assert raised == [win._mini]
    raised.clear()
    win._mini.hide()  # tray Show/Hide on a hidden mini player raises it
    win._tray._toggle_window()
    assert raised == [win._mini]
    assert not win.isVisible()

    win._mini.show()
    win.leave_mini()
    raised.clear()
    win._raise_active()
    assert raised == [win]


# Spec: TC-30-14
def test_mini_follows_the_theme(win: MainWindow) -> None:
    from album_builder.ui.theme import THEMES

    assert win.styleSheet()
    assert win._mini.styleSheet() == win.styleSheet()
    other = next(t for t in THEMES if t != win._current_theme)
    win._apply_theme(other, persist=False)
    assert win._mini.styleSheet() == win.styleSheet()
