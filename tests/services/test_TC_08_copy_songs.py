"""TC-08-23..26 - copy an album or playlist to a folder (Spec 08)."""

from __future__ import annotations

import errno
from pathlib import Path

import pytest

from album_builder.services import copy_songs as module
from album_builder.services.copy_songs import copy_songs
from album_builder.services.playlist_files import read_playlist_file


@pytest.fixture
def songs(tmp_path: Path) -> list[tuple[Path, None]]:
    source = tmp_path / "music"
    source.mkdir()
    paths = [source / "b side.MP3", source / "a.flac"]
    for path in paths:
        path.write_bytes(path.name.encode() * 1000)
    return [(path, None) for path in paths]


@pytest.fixture
def stick(tmp_path: Path) -> Path:
    folder = tmp_path / "stick"
    folder.mkdir()
    return folder


def test_songs_are_copied_in_order_with_a_playlist(songs, stick) -> None:
    # Spec: TC-08-23
    before = [path.read_bytes() for path, _ in songs]
    result = copy_songs("Road: Mix. ", songs, stick)
    assert result.folder == stick / "Road_ Mix"
    assert (result.copied, result.left_out, result.error) == (2, (), "")
    names = ["01 - b side.mp3", "02 - a.flac"]
    assert sorted(p.name for p in result.folder.iterdir()) == [*names, "playlist.m3u8"]
    assert [(result.folder / name).read_bytes() for name in names] == before
    # The playlist names its neighbours, so it still works on another computer.
    listed = (result.folder / "playlist.m3u8").read_text(encoding="utf-8").splitlines()
    assert [line for line in listed if not line.startswith("#")] == names
    assert read_playlist_file(result.folder / "playlist.m3u8").songs == [
        result.folder / name for name in names
    ]
    assert [path.read_bytes() for path, _ in songs] == before


def test_a_folder_already_there_is_never_touched(songs, stick) -> None:
    # Spec: TC-08-23
    (stick / "Mix").mkdir()
    (stick / "Mix" / "01 - b side.mp3").write_text("keep me", encoding="utf-8")
    assert copy_songs("Mix", songs, stick).folder == stick / "Mix (2)"
    assert (stick / "Mix" / "01 - b side.mp3").read_text(encoding="utf-8") == "keep me"
    assert len(list((stick / "Mix").iterdir())) == 1


def test_a_missing_song_is_left_out_and_named(songs, stick, tmp_path) -> None:
    # Spec: TC-08-24
    result = copy_songs("Mix", [(tmp_path / "gone.mp3", None), *songs], stick)
    assert (result.copied, result.left_out) == (2, ("gone.mp3",))
    assert len(read_playlist_file(result.folder / "playlist.m3u8").songs) == 2


def test_nothing_to_copy_makes_no_folder(stick, tmp_path) -> None:
    # Spec: TC-08-24
    result = copy_songs("Mix", [(tmp_path / "gone.mp3", None)], stick)
    assert (result.folder, result.left_out) == (None, ("gone.mp3",))
    assert list(stick.iterdir()) == []


def test_a_stopped_copy_leaves_nothing_behind(songs, stick) -> None:
    # Spec: TC-08-25
    done: list[int] = []
    result = copy_songs(
        "Mix", songs, stick, should_stop=lambda: bool(done), progress=done.append
    )
    assert result.cancelled and done == [1]
    assert list(stick.iterdir()) == []


def test_a_write_error_leaves_nothing_behind(songs, stick, monkeypatch) -> None:
    # Spec: TC-08-25
    calls: list[int] = []

    def full(fd: int) -> None:
        calls.append(fd)
        if len(calls) == 2:  # the first song is safely there by now
            raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(module.os, "fsync", full)
    result = copy_songs("Mix", songs, stick)
    assert result.folder is None and "No space left" in result.error
    assert list(stick.iterdir()) == []


def test_too_little_room_is_seen_before_copying(songs, stick, monkeypatch) -> None:
    # Spec: TC-08-25
    monkeypatch.setattr(
        module.shutil, "disk_usage", lambda _p: type("Usage", (), {"free": 10})()
    )
    assert copy_songs("Mix", songs, stick).no_room
    assert list(stick.iterdir()) == []


def test_a_destination_that_is_gone_is_an_error(songs, stick) -> None:
    # Spec: TC-08-25
    result = copy_songs("Mix", songs, stick / "unplugged")
    assert result.error and result.folder is None


def test_stopping_during_the_last_write_still_stops(songs, stick, monkeypatch) -> None:
    # Spec: TC-08-25. Flushing the last song to a slow stick can take a while.
    asked: list[int] = []
    monkeypatch.setattr(module.os, "fsync", asked.append)
    result = copy_songs("Mix", songs, stick, should_stop=lambda: len(asked) >= 2)
    assert result.cancelled and list(stick.iterdir()) == []


def test_what_could_not_be_removed_is_reported(songs, stick, monkeypatch) -> None:
    # Spec: TC-08-25. The stick was pulled out, or turned read-only.
    def gone(*_args, **_kwargs):
        raise OSError(errno.EROFS, "Read-only file system")

    monkeypatch.setattr(module.os, "fsync", gone)
    monkeypatch.setattr(module.Path, "unlink", gone)
    result = copy_songs("Mix", songs, stick)
    assert result.error and result.leftover == stick / "Mix"


def test_names_a_stick_or_player_would_refuse(songs, stick, tmp_path) -> None:
    # Spec: TC-08-23
    from types import SimpleNamespace

    source = tmp_path / "x.mpeg"
    source.write_bytes(b"x")
    not_text, line_break, wide = chr(0xDCFF), chr(0x85), chr(0x4E00)
    titles = [f"bad {not_text} name", f"two{line_break}lines", source.name, "a/b?", wide * 300]
    result = copy_songs(
        wide * 300,
        [(source, SimpleNamespace(title=t, artist="", album_artist="", duration_seconds=1))
         for t in titles],
        stick,
    )
    assert (result.copied, result.error) == (5, "")
    names = sorted(p.name for p in result.folder.glob("*.mp3"))
    assert names[:4] == [
        "01 - bad _ name.mp3", "02 - two lines.mp3", "03 - x.mp3", "04 - a_b_.mp3",
    ]
    # Every copied song is in the playlist.
    listed = read_playlist_file(result.folder / "playlist.m3u8").songs
    assert [path.name for path in listed] == names
