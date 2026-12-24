"""Saving hand-edited lyric times - Spec 07 TC-07-22."""

from __future__ import annotations

from pathlib import Path

from album_builder.domain.lyrics import LyricLine, Lyrics
from album_builder.persistence.lrc_io import is_lrc_fresh, read_lrc, write_edited_lrc

NEW = Lyrics(lines=(LyricLine(1.0, "one"), LyricLine(2.5, "two")))


def _song(tmp_path: Path) -> Path:
    song = tmp_path / "song.mp3"
    song.write_bytes(b"audio")
    return song


# Spec: TC-07-22
def test_headers_are_kept_but_not_the_offset(tmp_path: Path) -> None:
    song = _song(tmp_path)
    lrc = tmp_path / "song.lrc"
    lrc.write_text("[ti:Mine]\n[by:Me]\n[offset:+500]\n\n[00:09.00]one\n", encoding="utf-8")
    write_edited_lrc(song, NEW)
    assert lrc.read_text(encoding="utf-8") == (
        "[ti:Mine]\n[by:Me]\n\n[00:01.00]one\n[00:02.50]two\n")
    assert read_lrc(song).lines == NEW.lines
    assert is_lrc_fresh(song)


# Spec: TC-07-22
def test_the_oldest_version_is_kept_as_a_backup(tmp_path: Path) -> None:
    song = _song(tmp_path)
    original = b"[00:09.00]one\nmy own note\n[00:10.00]two\n"
    (tmp_path / "song.lrc").write_bytes(original)
    write_edited_lrc(song, NEW)
    write_edited_lrc(song, NEW)
    assert (tmp_path / "song.lrc.bak").read_bytes() == original


# Spec: TC-07-22
def test_a_song_with_no_lyrics_file_gets_one_and_no_backup(tmp_path: Path) -> None:
    song = _song(tmp_path)
    write_edited_lrc(song, NEW)
    assert read_lrc(song).lines == NEW.lines
    assert not (tmp_path / "song.lrc.bak").exists()


# Spec: TC-07-22 - some Windows editors start a file with a byte-order mark.
def test_a_byte_order_mark_does_not_lose_the_first_line(tmp_path: Path) -> None:
    song = _song(tmp_path)
    (tmp_path / "song.lrc").write_text(
        "[00:01.00]one\n[00:02.50]two\n[00:03.00]three\n", encoding="utf-8-sig")
    assert [ln.text for ln in read_lrc(song).lines] == ["one", "two", "three"]
