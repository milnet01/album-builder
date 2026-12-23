"""TC-10-30 - a full, missing or locked drive never closes the app (Spec 10)."""

from __future__ import annotations

import errno
from pathlib import Path

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtMultimedia import QMediaPlayer
from PyQt6.QtWidgets import QMessageBox

from album_builder.services.player import PlayerState

BASE = "album_builder.ui.main_window."


def _full(*_args, **_kwargs):
    raise OSError(errno.ENOSPC, "No space left on device")


@pytest.fixture
def warnings(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    shown: list[str] = []
    monkeypatch.setattr(f"{BASE}QMessageBox.warning", lambda *a, **_k: shown.append(a[2]))
    monkeypatch.setattr(
        f"{BASE}QMessageBox.question", lambda *_a, **_k: QMessageBox.StandardButton.Yes
    )
    return shown


def test_a_failed_state_save_is_told_once(main_window, monkeypatch) -> None:
    # Spec: TC-10-30. It repeats every 10 seconds while a song plays.
    toasts: list[str] = []
    monkeypatch.setattr(main_window, "_show_toast", toasts.append)
    with monkeypatch.context() as patched:
        patched.setattr(f"{BASE}save_state", _full)
        main_window._state_save_timer.timeout.emit()
        main_window._state_save_timer.timeout.emit()
        assert len(toasts) == 1 and "No space left" in toasts[0]
    main_window._state_save_timer.timeout.emit()
    assert len(toasts) == 1


def test_a_failed_album_or_playlist_save_is_told(main_window, monkeypatch) -> None:
    # Spec: TC-10-30
    toasts: list[str] = []
    monkeypatch.setattr(main_window, "_show_toast", toasts.append)
    main_window._store.save_failed.emit("a")
    main_window._playlist_store.save_failed.emit("b")
    main_window._smart_store.save_failed.emit("c")
    assert len(toasts) == 3


def test_creating_and_deleting_an_album_report_a_disk_error(
    main_window, warnings, monkeypatch
) -> None:
    # Spec: TC-10-30
    album = main_window._store.create(name="Mix", target_count=2)
    monkeypatch.setattr(main_window._store, "delete", _full)
    main_window._on_delete_album(album.id)
    monkeypatch.setattr(f"{BASE}QInputDialog.getText", lambda *_a, **_k: ("New", True))
    monkeypatch.setattr(f"{BASE}QInputDialog.getInt", lambda *_a, **_k: (3, True))
    monkeypatch.setattr(main_window._store, "create", _full)
    main_window._on_new_album()
    assert len(warnings) == 2 and all("No space left" in text for text in warnings)
    assert main_window._store.get(album.id) is not None


def test_a_dropped_network_drive_is_reported(main_window, monkeypatch) -> None:
    # Spec: TC-10-30
    def gone(*_args, **_kwargs):
        raise OSError(errno.ENOTCONN, "Transport endpoint is not connected")

    player = main_window._player
    errors: list = []
    player.error.connect(lambda *args: errors.append(args))
    monkeypatch.setattr(player, "_source", Path("/net/a.mp3"))
    monkeypatch.setattr(Path, "exists", gone)
    player._on_error(QMediaPlayer.Error.ResourceError, "Could not open file")
    assert len(errors) == 1


def test_starting_without_the_music_keeps_the_saved_queue(main_window, monkeypatch) -> None:
    # Spec: TC-26-17
    from types import SimpleNamespace

    songs = list(main_window._library_watcher.library().tracks)[:2]
    main_window._controller.play_tracks(songs)
    main_window._save_state_now(12.0)
    saved = main_window._state.playback
    assert len(saved.entries) == 2
    main_window._controller.play_tracks([])
    monkeypatch.setattr(
        main_window._library_watcher, "library", lambda: SimpleNamespace(tracks=())
    )
    main_window._save_state_now()
    assert main_window._state.playback == saved
    assert main_window._state.position_seconds == 12.0


def test_play_after_looking_at_another_row_shows_the_right_song(main_window) -> None:
    # Spec: TC-06-28
    first, second = list(main_window._library_watcher.library().tracks)[:2]
    main_window._controller.play_tracks([first])
    main_window._player.stop()
    main_window._on_row_body_clicked(second.path)
    card = main_window._surfaces[0]
    shown: list = []
    original = card.set_track
    card.set_track = lambda track: (shown.append(track), original(track))
    main_window._player.state_changed.emit(PlayerState.PLAYING)
    assert shown and shown[-1].path == first.path


def test_song_text_is_never_formatting(main_window) -> None:
    # Spec: TC-06-29. A comment holding an <img> loaded a picture from the disk.
    from album_builder.ui.mini_player import MiniPlayer
    from album_builder.ui.now_playing_card import NowPlayingCard

    cards = main_window.findChildren(NowPlayingCard) + [
        w for w in vars(main_window).values() if isinstance(w, MiniPlayer)
    ]
    assert len(cards) >= 2
    for card in cards:
        for name in ("title", "artist", "album", "composer", "comment"):
            label = getattr(card, f"{name}_label", None)
            if label is not None:
                assert label.textFormat() == Qt.TextFormat.PlainText, (type(card), name)
