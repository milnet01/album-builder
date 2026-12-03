"""Spec 31 §4.1: genre, year and file date on `Track`, across containers."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

import pytest
from mutagen import File as MutagenFile
from mutagen.id3 import ID3, TCON, TDRC

from album_builder.domain.track import Track

FIXTURES = Path(__file__).parent.parent / "fixtures"

# Genre key, year key per non-ID3 container (Spec 31 §4.1 table).
_KEYS = {
    ".flac": ("genre", "date"),
    ".m4a": ("\xa9gen", "\xa9day"),
    ".wma": ("WM/Genre", "WM/Year"),
}


def _copy(tmp_path: Path, ext: str) -> Path:
    target = tmp_path / f"track{ext}"
    target.write_bytes((FIXTURES / f"silent_1s{ext}").read_bytes())
    return target


def _tag(tmp_path: Path, ext: str, genres: list[str], year: str, *, id3v: int = 4) -> Path:
    target = _copy(tmp_path, ext)
    if ext == ".mp3":
        id3 = ID3()
        id3.add(TCON(encoding=3, text=genres))
        id3.add(TDRC(encoding=3, text=[year]))
        # ID3v2.3 has no multi-value separator, so several genres need v2.4.
        id3.save(target, v2_version=id3v)
        return target
    audio = MutagenFile(target)
    genre_key, year_key = _KEYS[ext]
    audio[genre_key] = genres
    audio[year_key] = [year]
    audio.save()
    return target


@pytest.mark.parametrize("ext", [".mp3", ".flac", ".m4a", ".wma"])
# Spec: TC-31-01
def test_genre_and_year_per_container(tmp_path: Path, ext: str) -> None:
    track = Track.from_path(_tag(tmp_path, ext, ["Rock", "Jazz"], "1994-05-01"))
    assert track.genre == "Rock; Jazz"
    assert track.year == 1994


# Spec: TC-31-01
def test_id3v23_numeric_genre_loses_its_slash(tmp_path: Path) -> None:
    track = Track.from_path(_tag(tmp_path, ".mp3", ["(17)/Jazz"], "1994", id3v=3))
    assert track.genre == "Rock; Jazz"
    assert track.year == 1994


@pytest.mark.parametrize("ext", [".flac", ".m4a", ".wma"])
# Spec: TC-31-01
def test_year_without_four_digits_is_none(tmp_path: Path, ext: str) -> None:
    track = Track.from_path(_tag(tmp_path, ext, ["Pop"], "abcd"))
    assert track.year is None


@pytest.mark.parametrize("ext", [".mp3", ".flac", ".m4a", ".wma"])
# Spec: TC-31-01
def test_untagged_file_has_no_genre_or_year(tmp_path: Path, ext: str) -> None:
    track = Track.from_path(_copy(tmp_path, ext))
    assert track.genre == ""
    assert track.year is None


# Spec: TC-31-02
def test_modified(tmp_path: Path) -> None:
    path = _copy(tmp_path, ".flac")
    instant = datetime(2021, 3, 4, 5, 6, 7, tzinfo=UTC)
    os.utime(path, (instant.timestamp(), instant.timestamp()))
    track = Track.from_path(path)
    assert track.modified == instant
    assert track.modified.tzinfo is not None
    assert Track.from_path(tmp_path / "gone.flac", allow_missing=True).modified is None
