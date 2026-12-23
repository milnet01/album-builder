"""TC-17-32..35 - Spec 17 Playlist files: other players' M3U, XSPF and PLS."""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from album_builder.services.playlist_files import (
    PLAYLIST_SUFFIXES,
    PlaylistFileError,
    read_playlist_file,
    write_playlist_file,
)

ACCENTED = "caf" + chr(0xE9)
CHINESE = chr(0x590F) + chr(0x65E5)


def _track(title: str, artist: str | None = "Band", seconds: float | None = 61.4):
    return SimpleNamespace(
        title=title, artist=artist, album_artist=None, duration_seconds=seconds
    )


@pytest.mark.parametrize("suffix", PLAYLIST_SUFFIXES)
def test_a_written_playlist_reads_back_the_same(tmp_path: Path, suffix: str) -> None:
    # Spec: TC-17-32. Awkward names, a repeat, and a song not in the library.
    songs = [
        tmp_path / "a & b <c> #1 100%.mp3", tmp_path / f"{CHINESE} {ACCENTED}.flac",
        tmp_path / "gone.mp3", tmp_path / "a & b <c> #1 100%.mp3",
    ]
    tracks = [_track("A & B\nlive"), _track("Summer", None), None, _track("A & B\nlive")]
    target = tmp_path / f"list{suffix}"
    assert write_playlist_file(target, "Road & Trip", zip(songs, tracks, strict=True)) == []
    read = read_playlist_file(target)
    assert read.songs == songs
    assert read.other == []
    assert read.name == ("list" if suffix == ".pls" else "Road & Trip")  # PLS holds no name


def test_written_details(tmp_path: Path) -> None:
    # Spec: TC-17-32
    song = tmp_path / "a.mp3"
    write_playlist_file(tmp_path / "p.m3u8", "Mix", [(song, _track("One"))])
    assert (tmp_path / "p.m3u8").read_text(encoding="utf-8") == (
        f"#EXTM3U\n#PLAYLIST:Mix\n#EXTINF:61,Band - One\n{song}\n"
    )
    write_playlist_file(tmp_path / "p.pls", "Mix", [(song, _track("One")), (song, None)])
    assert (tmp_path / "p.pls").read_text(encoding="utf-8") == (
        f"[playlist]\nFile1={song}\nTitle1=Band - One\nLength1=61\n"
        f"File2={song}\nTitle2=a\nLength2=-1\nNumberOfEntries=2\nVersion=2\n"
    )
    write_playlist_file(tmp_path / "p.xspf", "Mix", [(song, _track("One"))])
    xspf = (tmp_path / "p.xspf").read_text(encoding="utf-8")
    assert '<playlist version="1" xmlns="http://xspf.org/ns/0/">' in xspf
    assert "<duration>61000</duration>" in xspf and "<creator>Band</creator>" in xspf


@pytest.mark.parametrize("suffix", PLAYLIST_SUFFIXES)
def test_a_line_break_in_a_file_name(tmp_path: Path, suffix: str) -> None:
    # Spec: TC-17-33. Only XSPF can hold it; the others would list a wrong file.
    odd, plain = tmp_path / "two\nlines.mp3", tmp_path / "plain.mp3"
    target = tmp_path / f"list{suffix}"
    left_out = write_playlist_file(target, "Mix", [(odd, None), (plain, None)])
    kept = read_playlist_file(target).songs
    assert (left_out, kept) == (([], [odd, plain]) if suffix == ".xspf" else ([odd], [plain]))


def test_reads_what_other_players_write(tmp_path: Path) -> None:
    # Spec: TC-17-34. Relative paths, Windows slashes and code page, file
    # addresses, web streams, entries out of order.
    def read(name: str, data: bytes):
        (tmp_path / name).write_bytes(data)
        return read_playlist_file(tmp_path / name)

    lines = f"sub\\{ACCENTED}.mp3\r\n\r\nhttp://radio.example/live\r\n"
    m3u = read("old.m3u", lines.encode("cp1252"))
    assert m3u.songs == [tmp_path / "sub" / f"{ACCENTED}.mp3"]
    assert m3u.other == ["http://radio.example/live"]
    assert m3u.name == "old"
    bom = read("bom.m3u8", "#EXTM3U\n#EXTINF:1,x\nfile:///music/a%20b.mp3\n".encode("utf-8-sig"))
    assert bom.songs == [Path("/music/a b.mp3")]
    pls = read("p.pls", b"[playlist]\nFile10=/m/j.mp3\nfile2=/m/b.mp3\nTitle2=B\n")
    assert pls.songs == [Path("/m/b.mp3"), Path("/m/j.mp3")]
    xspf = read("p.xspf", (
        b'<playlist xmlns="http://xspf.org/ns/0/"><title> Mix\n</title><trackList>'
        b"<track><location>sub/a%20b.mp3</location></track><track><title>none</title></track>"
        b"<track><location>file:///music/c.mp3</location></track></trackList></playlist>"
    ))
    assert xspf.name == "Mix"
    assert xspf.songs == [tmp_path / "sub" / "a b.mp3", Path("/music/c.mp3")]


@pytest.mark.parametrize(("name", "data"), [
    ("song.m3u", b"ID3" + bytes(2) + b"binary"),
    ("p.pls", b"just text"),
    ("p.xspf", b"<playlist>"),
    ("p.xspf", b"<html></html>"),
    ("p.xspf", b'<!DOCTYPE p [<!ENTITY a "aaaa">]><playlist><title>&a;</title></playlist>'),
    ("p.txt", b"/a.mp3"),
])
def test_refuses_what_is_not_a_playlist(tmp_path: Path, name: str, data: bytes) -> None:
    # Spec: TC-17-35
    (tmp_path / name).write_bytes(data)
    with pytest.raises(PlaylistFileError):
        read_playlist_file(tmp_path / name)


def test_odd_entries_never_raise(tmp_path: Path) -> None:
    # Spec: TC-17-35
    (tmp_path / "p.xspf").write_bytes(
        b"<playlist><trackList><track><location>file:///a%00b.mp3</location></track>"
        b"<track><location>http://[bad</location></track></trackList></playlist>"
    )
    read = read_playlist_file(tmp_path / "p.xspf")
    assert read.songs == [] and len(read.other) == 2


def test_a_file_named_only_with_spaces_still_gets_a_name(tmp_path: Path) -> None:
    # Spec: TC-17-35. An empty name would close the app when the playlist is made.
    (tmp_path / "  .m3u").write_text("/a.mp3\n", encoding="utf-8")
    assert read_playlist_file(tmp_path / "  .m3u").name == "Playlist"


def test_a_file_of_blank_lines_reads_quickly(tmp_path: Path) -> None:
    # Spec: TC-17-35. The search for File lines once took time with the square of these.
    import time

    (tmp_path / "p.pls").write_text("[playlist]" + "\n" * 300_000, encoding="utf-8")
    start = time.process_time()
    assert read_playlist_file(tmp_path / "p.pls").songs == []
    assert time.process_time() - start < 5


@pytest.mark.skipif(os.name == "nt", reason="Windows reads these as network paths")
def test_a_file_on_another_computer_is_not_a_local_path(tmp_path: Path) -> None:
    # Spec: TC-17-34
    (tmp_path / "a.m3u").write_text(
        "file://server/share/a.mp3\nfile://localhost/b.mp3\n", encoding="utf-8"
    )
    read = read_playlist_file(tmp_path / "a.m3u")
    assert (read.songs, read.other) == ([Path("/b.mp3")], ["file://server/share/a.mp3"])
