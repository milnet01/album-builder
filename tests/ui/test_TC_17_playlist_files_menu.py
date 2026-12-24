"""TC-17-36/37 - File > Import Playlist and Export Playlist (Spec 17)."""

from __future__ import annotations

from pathlib import Path

import pytest

from album_builder.services.playlist_files import read_playlist_file


@pytest.fixture
def dialogs(monkeypatch: pytest.MonkeyPatch):
    """Answers for the file dialogs and the replace question; records messages."""
    class Dialogs:
        chosen = ""
        replace = True
        messages: list[str]

    answers = Dialogs()
    answers.messages = []
    base = "album_builder.ui.main_window."
    for ask in ("getOpenFileName", "getSaveFileName"):
        monkeypatch.setattr(f"{base}QFileDialog.{ask}", lambda *_a, **_k: (answers.chosen, ""))
    for show in ("information", "warning"):
        monkeypatch.setattr(
            f"{base}QMessageBox.{show}", lambda *a, **_k: answers.messages.append(a[2])
        )

    def question(*args, **_kwargs):
        from PyQt6.QtWidgets import QMessageBox
        answers.messages.append(args[2])
        buttons = QMessageBox.StandardButton
        return buttons.Yes if answers.replace else buttons.No

    monkeypatch.setattr(f"{base}QMessageBox.question", question)
    return answers


def _songs(win) -> list[Path]:
    return [track.path for track in win._library_watcher.library().tracks]


def _trigger(win, text: str) -> None:
    file_menu = next(a.menu() for a in win.menuBar().actions() if a.text() == "File")
    next(a for a in file_menu.actions() if a.text() == text).trigger()


def test_import_adds_a_playlist_of_the_songs_you_have(main_window, dialogs, tmp_path) -> None:
    # Spec: TC-17-36
    first, second = _songs(main_window)[:2]
    source = tmp_path / "from-elsewhere.m3u8"
    source.write_text(
        f"#EXTM3U\n#PLAYLIST:Road\n{second}\n/nowhere/lost.mp3\n{first}\nhttp://radio.example/x\n",
        encoding="utf-8",
    )
    dialogs.chosen = str(source)
    _trigger(main_window, "Import Playlist...")
    [playlist] = main_window._playlist_store.playlists()
    assert (playlist.name, playlist.track_paths) == ("Road", [second, first])
    assert main_window.playlists_pane.current_playlist_id() == playlist.id
    [message] = dialogs.messages
    assert "/nowhere/lost.mp3" in message and "http://radio.example/x" in message
    assert "Songs added: 2" in message


def test_import_that_finds_nothing_makes_no_playlist(main_window, dialogs, tmp_path) -> None:
    # Spec: TC-17-36
    for name, text in (("a.m3u", "/nowhere/lost.mp3\n"), ("b.xspf", "nonsense")):
        (tmp_path / name).write_text(text, encoding="utf-8")
        dialogs.chosen = str(tmp_path / name)
        _trigger(main_window, "Import Playlist...")
    dialogs.chosen = str(tmp_path / "missing.pls")
    _trigger(main_window, "Import Playlist...")
    dialogs.chosen = ""  # cancelled
    _trigger(main_window, "Import Playlist...")
    assert main_window._playlist_store.playlists() == []
    assert len(dialogs.messages) == 3


def test_a_long_list_of_left_out_songs_is_cut_short(main_window, dialogs, tmp_path) -> None:
    # Spec: TC-17-36. A message taller than the screen would hide its button.
    lost = "".join(f"/nowhere/{i}.mp3\n" for i in range(50))
    (tmp_path / "a.m3u").write_text(f"{_songs(main_window)[0]}\n{lost}", encoding="utf-8")
    dialogs.chosen = str(tmp_path / "a.m3u")
    _trigger(main_window, "Import Playlist...")
    [message] = dialogs.messages
    assert len(message.splitlines()) < 20 and "40" in message


def test_export_writes_the_selected_playlist(main_window, dialogs, tmp_path) -> None:
    # Spec: TC-17-37
    store, songs = main_window._playlist_store, _songs(main_window)
    playlist = store.create("Mine", [*songs[:2], tmp_path / "gone.mp3"])
    main_window.playlists_pane.select_playlist(playlist.id)
    dialogs.chosen = str(tmp_path / "out.pls")
    _trigger(main_window, "Export Playlist...")
    assert read_playlist_file(tmp_path / "out.pls").songs == playlist.track_paths
    assert dialogs.messages == []


def test_export_with_no_file_ending_asks_before_replacing(main_window, dialogs, tmp_path) -> None:
    # Spec: TC-17-37. The dialog only asked about the name as typed.
    playlist = main_window._playlist_store.create("Mine", _songs(main_window)[:1])
    main_window.playlists_pane.select_playlist(playlist.id)
    dialogs.chosen = str(tmp_path / "out")
    _trigger(main_window, "Export Playlist...")
    target = tmp_path / "out.m3u8"
    assert read_playlist_file(target).songs == playlist.track_paths
    assert dialogs.messages == []
    target.write_text("keep me", encoding="utf-8")
    dialogs.replace = False
    _trigger(main_window, "Export Playlist...")
    assert target.read_text(encoding="utf-8") == "keep me"
    assert len(dialogs.messages) == 1


def test_export_without_a_playlist_or_a_writable_place(main_window, dialogs, tmp_path) -> None:
    # Spec: TC-17-37
    _trigger(main_window, "Export Playlist...")
    playlist = main_window._playlist_store.create("Mine", _songs(main_window)[:1])
    main_window.playlists_pane.select_playlist(playlist.id)
    dialogs.chosen = str(tmp_path / "no-such-folder" / "out.m3u8")
    _trigger(main_window, "Export Playlist...")
    assert len(dialogs.messages) == 1 and "out.m3u8" in dialogs.messages[0]


def test_a_hostile_entry_cannot_fill_the_screen(main_window, dialogs, tmp_path) -> None:
    # Spec: TC-17-36
    lost = "/x" + "%0A" * 500 + "y" * 5000 + ".mp3"
    (tmp_path / "a.xspf").write_text(
        "<playlist><trackList>"
        f"<track><location>{_songs(main_window)[0].as_uri()}</location></track>"
        f"<track><location>{lost}</location></track></trackList></playlist>", encoding="utf-8",
    )
    dialogs.chosen = str(tmp_path / "a.xspf")
    _trigger(main_window, "Import Playlist...")
    [message] = dialogs.messages
    assert len(message.splitlines()) < 10 and max(map(len, message.splitlines())) < 200


def test_a_song_path_that_loops_is_left_out(main_window, dialogs, tmp_path, monkeypatch) -> None:
    # Spec: TC-17-36. Python 3.11 and 3.12 raise RuntimeError for a symlink loop.
    from album_builder.domain.library import Library

    real_find = Library.find

    # Only this path loops: a window left from an earlier test may refresh
    # its own library meanwhile, and that must not trip over the patch.
    def loop(self, path):
        if "loop" in path.parts:
            raise RuntimeError("Symlink loop")
        return real_find(self, path)

    (tmp_path / "a.m3u").write_text("/loop/a.mp3\n", encoding="utf-8")
    dialogs.chosen = str(tmp_path / "a.m3u")
    monkeypatch.setattr(Library, "find", loop)
    main_window._on_import_playlist()
    assert main_window._playlist_store.playlists() == []
    assert len(dialogs.messages) == 1


def test_export_to_a_name_that_is_too_long_says_so(main_window, dialogs, tmp_path) -> None:
    # Spec: TC-17-37. The added ending takes it past the disk's limit.
    playlist = main_window._playlist_store.create("Mine", _songs(main_window)[:1])
    main_window.playlists_pane.select_playlist(playlist.id)
    dialogs.chosen = str(tmp_path / ("n" * 252))
    main_window._on_export_playlist()
    assert len(dialogs.messages) == 1


def test_a_message_shows_tags_as_they_are(main_window) -> None:
    # Spec: TC-17-36. A playlist's name comes from someone else's file.
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel

    labels = main_window._toast.findChildren(QLabel)
    assert labels and all(x.textFormat() == Qt.TextFormat.PlainText for x in labels)
