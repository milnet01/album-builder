"""TC-08-26 - File > Copy Album / Copy Playlist to a Folder (Spec 08)."""

from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtWidgets import QPushButton

from album_builder.services.copy_songs import CopyResult

BASE = "album_builder.ui.main_window."


@pytest.fixture
def messages(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    shown: list[str] = []
    for kind in ("information", "warning"):
        monkeypatch.setattr(f"{BASE}QMessageBox.{kind}", lambda *a, **_k: shown.append(a[2]))
    return shown


@pytest.fixture
def stick(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    folder = tmp_path / "stick"
    folder.mkdir()
    monkeypatch.setattr(
        f"{BASE}QFileDialog.getExistingDirectory", lambda *_a, **_k: str(folder)
    )
    return folder


def _trigger(win, text: str) -> None:
    file_menu = next(a.menu() for a in win.menuBar().actions() if a.text() == "File")
    next(a for a in file_menu.actions() if a.text() == text).trigger()


def _playlist(win, paths: list[Path]) -> None:
    playlist = win._playlist_store.create("Mine", paths)
    win.playlists_pane.select_playlist(playlist.id)


def _songs(win) -> list[Path]:
    return [track.path for track in win._library_watcher.library().tracks]


def _wait(win, qtbot) -> None:
    qtbot.waitUntil(lambda: win._copy_worker is None, timeout=20_000)


def test_copying_the_selected_playlist(main_window, messages, stick, qtbot) -> None:
    # Spec: TC-08-26
    _playlist(main_window, _songs(main_window)[:2])
    _trigger(main_window, "Copy Playlist to a Folder...")
    _wait(main_window, qtbot)
    assert len(list((stick / "Mine").glob("*.mp3"))) == 2
    assert messages == [] and main_window._copy_progress is None


def test_copying_the_open_album(main_window, messages, stick, qtbot) -> None:
    # Spec: TC-08-26
    album = main_window._store.create(name="Mix", target_count=2)
    main_window._store.set_current(album.id)
    main_window.top_bar.switcher.set_current(album.id)
    _trigger(main_window, "Copy Album to a Folder...")
    assert list(stick.iterdir()) == []  # no songs yet
    song = _songs(main_window)[0]
    album.select(song)
    _trigger(main_window, "Copy Album to a Folder...")
    _wait(main_window, qtbot)
    [copy] = (stick / "Mix").glob("*.mp3")
    assert copy.read_bytes() == song.read_bytes()


def test_a_song_that_is_gone_is_named(main_window, messages, stick, qtbot, tmp_path) -> None:
    # Spec: TC-08-26
    _playlist(main_window, [_songs(main_window)[0], tmp_path / "gone.mp3"])
    _trigger(main_window, "Copy Playlist to a Folder...")
    _wait(main_window, qtbot)
    [message] = messages
    assert "gone.mp3" in message and "Songs copied: 1" in message


def test_no_selection_or_cancel_copies_nothing(main_window, messages, stick, monkeypatch) -> None:
    # Spec: TC-08-26
    main_window.playlists_pane.playlists_list.setCurrentRow(-1)
    _trigger(main_window, "Copy Playlist to a Folder...")
    _playlist(main_window, _songs(main_window)[:1])
    monkeypatch.setattr(f"{BASE}QFileDialog.getExistingDirectory", lambda *_a, **_k: "")
    _trigger(main_window, "Copy Playlist to a Folder...")
    assert main_window._copy_worker is None and list(stick.iterdir()) == []


def test_each_failure_is_told(main_window, messages) -> None:
    # Spec: TC-08-26
    main_window._report_copy("Copy", CopyResult(no_room=True))
    main_window._report_copy("Copy", CopyResult(error="stick unplugged"))
    main_window._report_copy("Copy", CopyResult(cancelled=True))
    assert len(messages) == 2 and "stick unplugged" in messages[1]
    main_window._report_copy("Copy", CopyResult(error="read-only", leftover=Path("/stick/Mix")))
    assert "/stick/Mix" in messages[2] and "Nothing was left" not in messages[2]


def test_closing_the_window_stops_a_copy(
    main_window, messages, stick, monkeypatch, qtbot
) -> None:
    # Spec: TC-08-26. A thread destroyed while running ends the app with a crash.
    import time

    from album_builder.services import copy_songs

    monkeypatch.setattr(copy_songs.os, "fsync", lambda _fd: time.sleep(0.1))
    _playlist(main_window, _songs(main_window)[:1] * 200)  # 20 seconds of copying
    _trigger(main_window, "Copy Playlist to a Folder...")
    worker = main_window._copy_worker
    qtbot.waitUntil(lambda: any(stick.iterdir()), timeout=20_000)
    main_window.close()
    assert worker.isFinished() and list(stick.iterdir()) == []


def test_cancel_stops_and_the_dialog_stays_closed(
    main_window, messages, stick, monkeypatch, qtbot
) -> None:
    # Spec: TC-08-26
    import time

    from album_builder.services import copy_songs

    monkeypatch.setattr(copy_songs.os, "fsync", lambda _fd: time.sleep(0.1))
    _playlist(main_window, _songs(main_window)[:1] * 200)
    _trigger(main_window, "Copy Playlist to a Folder...")
    progress = main_window._copy_progress
    # The button, as a user would: QProgressDialog.cancel() sends no `canceled`.
    progress.findChild(QPushButton).click()
    main_window._on_copy_progress(3)
    assert not progress.isVisible()
    _wait(main_window, qtbot)
    assert list(stick.iterdir()) == []
