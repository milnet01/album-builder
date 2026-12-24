"""What a shop would ask to be better - Spec 09 TC-09-34."""

from __future__ import annotations

import io
import wave
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import mutagen
import pytest
from PIL import Image, ImageFile
from PyQt6.QtWidgets import QMessageBox

from album_builder.domain.album import Album
from album_builder.domain.library import Library
from album_builder.services.release_check import has_cd_quality, release_notes
from album_builder.services.report import _normalise_cover


def _picture(width: int, height: int, kind: str = "PNG") -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (width, height)).save(out, kind)
    return out.getvalue()


def _wav(path: Path, *, rate: int = 44_100, width: int = 2) -> Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(bytes(width * 100))
    return path


@pytest.fixture
def notes_for(tmp_path, tagged_track):
    """Notes for a one-song album; keywords change the song."""
    sample = Library.scan(tagged_track("a.mp3").parent).tracks[0]
    good = {"path": _wav(tmp_path / "good.wav"), "lyrics_text": "la",
            "cover_data": _picture(1400, 1400)}

    def notes(**changes) -> list[str]:
        track = replace(sample, **(good | changes))
        album = Album.create(name="x", target_count=1)
        album.track_paths = [track.path]
        return release_notes(album, Library(folder=tmp_path, tracks=(track,)))

    return notes


# Spec: TC-09-34
def test_an_album_a_shop_would_take_gets_no_notes(notes_for) -> None:
    assert notes_for() == []


# Spec: TC-09-34
@pytest.mark.parametrize("cover, says", [
    (_picture(1399, 1399), "1399 x 1399"),
    (_picture(2000, 1500), "2000 x 1500"),
    (None, "no cover picture"),
    (b"not a picture", "no cover picture"),
    (_picture(1400, 1400)[:-3000], "no cover picture"),
])
def test_a_cover_too_small_or_not_square_is_named(notes_for, cover, says) -> None:
    [note] = notes_for(cover_data=cover)
    assert says in note


# Spec: TC-09-34 - importing WeasyPrint makes Pillow accept cut-off pictures.
@pytest.mark.parametrize("kind", ["PNG", "JPEG"])
def test_a_cut_off_cover_is_named_after_a_pdf_was_made(notes_for, monkeypatch, kind) -> None:
    monkeypatch.setattr(ImageFile, "LOAD_TRUNCATED_IMAGES", True)
    whole = _picture(1400, 1400, kind)
    [note] = notes_for(cover_data=whole[:len(whole) // 2])
    assert "no cover picture" in note
    assert ImageFile.LOAD_TRUNCATED_IMAGES  # WeasyPrint still gets its setting


# Spec: TC-09-34 - the report passes over the same pictures, large or small.
@pytest.mark.parametrize("kind", ["PNG", "JPEG"])
@pytest.mark.parametrize("side", [400, 1400])
@pytest.mark.parametrize("pdf_made", [False, True])
def test_the_report_never_prints_a_cut_off_cover(monkeypatch, kind, side, pdf_made) -> None:
    monkeypatch.setattr(ImageFile, "LOAD_TRUNCATED_IMAGES", pdf_made)
    whole = _picture(side, side, kind)
    assert _normalise_cover(whole)
    assert _normalise_cover(whole[:len(whole) // 2]) is None


# Spec: TC-09-34
def test_blank_lyrics_count_as_none(notes_for) -> None:
    assert notes_for(lyrics_text=" \n") == ["Songs with no lyrics: 1."]


# Spec: TC-09-34
def test_a_compressed_song_is_counted(notes_for, tagged_track) -> None:
    [note] = notes_for(path=tagged_track("b.mp3"))
    assert "below CD quality, such as MP3: 1." in note


# Spec: TC-09-34
def test_a_missing_song_is_left_to_the_other_warnings(notes_for) -> None:
    assert notes_for(is_missing=True, cover_data=None) == []


# Spec: TC-09-34
def test_cd_quality_needs_16_bits_and_44100(tmp_path) -> None:
    assert has_cd_quality(_wav(tmp_path / "ok.wav"))
    assert not has_cd_quality(_wav(tmp_path / "slow.wav", rate=22_050))
    assert not has_cd_quality(_wav(tmp_path / "8bit.wav", width=1))


# Spec: TC-09-34 - both report 16 bits; only the codec differs.
@pytest.mark.parametrize("codec, good", [("mp4a.40.2", False), ("alac", True)])
def test_an_mp4_file_is_judged_by_its_codec(monkeypatch, codec, good) -> None:
    info = SimpleNamespace(codec=codec, bits_per_sample=16, sample_rate=44_100)
    monkeypatch.setattr(mutagen, "File", lambda _p: SimpleNamespace(info=info))
    assert has_cd_quality(Path("x.m4a")) is good


# Spec: TC-09-34
def test_an_unreadable_file_is_not_blamed(tmp_path, monkeypatch) -> None:
    assert has_cd_quality(tmp_path / "gone.flac")
    (tmp_path / "text.wma").write_text("not audio", encoding="utf-8")
    assert has_cd_quality(tmp_path / "text.wma")

    def broken(_path):
        raise IndexError("damaged")

    monkeypatch.setattr(mutagen, "File", broken)
    assert has_cd_quality(tmp_path / "bad.flac")


# Spec: TC-09-34
def test_the_albums_own_cover_is_the_one_measured(tmp_path, tagged_track) -> None:
    library = Library.scan(tagged_track("a.mp3").parent)
    own = tmp_path / "own.png"
    own.write_bytes(_picture(10, 20))
    album = Album.create(name="x", target_count=1)
    album.track_paths = [library.tracks[0].path]
    album.cover_override = own
    assert "10 x 20" in release_notes(album, library)[0]


# Spec: TC-09-34 - the report falls back to the first song's cover too.
@pytest.mark.parametrize("own", ["broken.png", "gone.png", "nul\0.png"])
def test_a_bad_own_cover_gives_way_to_the_first_songs(tmp_path, tagged_track, own) -> None:
    song = replace(Library.scan(tagged_track("a.mp3").parent).tracks[0],
                   cover_data=_picture(30, 40))
    (tmp_path / "broken.png").write_bytes(b"not a picture")
    album = Album.create(name="x", target_count=1)
    album.track_paths = [song.path]
    album.cover_override = tmp_path / own
    assert "30 x 40" in release_notes(album, Library(folder=tmp_path, tracks=(song,)))[0]


# Spec: TC-09-34
def test_the_approve_dialog_shows_the_notes(main_window_for_release, monkeypatch) -> None:
    window, album = main_window_for_release
    shown = []
    monkeypatch.setattr(QMessageBox, "exec", lambda box: shown.append(box.text()))
    window._on_approve(album.id)
    assert "Only if you plan to sell this album:\n  - " in shown[0]
    assert "such as MP3: 1." in shown[0]


@pytest.fixture
def main_window_for_release(qtbot, tracks_dir, tmp_path, monkeypatch):
    from album_builder.persistence.state_io import AppState
    from album_builder.services.album_store import AlbumStore
    from album_builder.services.library_watcher import LibraryWatcher
    from album_builder.ui.main_window import MainWindow

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    watcher = LibraryWatcher(tracks_dir)
    window = MainWindow(AlbumStore(tmp_path / "Albums"), watcher, AppState(), tmp_path)
    qtbot.addWidget(window)
    album = window._store.create(name="Mine", target_count=1)
    album.select(watcher.library().tracks[0].path)
    return window, album
