"""Read and write other players' playlist files: M3U, M3U8, XSPF and PLS
(Spec 17 Playlist files).

Songs are named by where they are on the computer; no song file is opened,
copied or changed. A file being read is untrusted: anything that is not a song on
this computer, such as a web address, comes back in `other`, never raises.
"""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import url2pathname

from album_builder.domain.library import Track
from album_builder.persistence.atomic_io import atomic_write_text
from album_builder.services.export import (
    _track_artist,
    _track_duration_seconds,
    _track_title,
)

PLAYLIST_SUFFIXES = (".m3u8", ".m3u", ".xspf", ".pls")
_MAX_BYTES = 10_000_000  # far past any real playlist; stops a wrong file filling memory
_MAX_NAME = 200  # characters; a file's own name for itself could be any length
_XSPF = "http://xspf.org/ns/0/"
_ADDRESS = re.compile(r"[A-Za-z][A-Za-z0-9+.-]+://")
_NUL = chr(0)


class PlaylistFileError(ValueError):
    """The file is not a playlist this module can read."""


@dataclass
class PlaylistFile:
    """What a playlist file holds, in its own order."""

    name: str
    songs: list[Path] = field(default_factory=list)
    other: list[str] = field(default_factory=list)  # entries that are not local files


# --- reading ----------------------------------------------------------------


def read_playlist_file(path: Path) -> PlaylistFile:
    """Raises OSError when `path` cannot be read and PlaylistFileError when it
    is not a playlist. A playlist with no name of its own gets the file's."""
    with open(path, "rb") as fh:
        data = fh.read(_MAX_BYTES + 1)
    if len(data) > _MAX_BYTES or _NUL.encode() in data:
        raise PlaylistFileError(path.name)
    match path.suffix.lower():
        case ".m3u" | ".m3u8":
            name, entries = _parse_m3u(_decode(data))
        case ".pls":
            name, entries = _parse_pls(_decode(data))
        case ".xspf":
            name, entries = _parse_xspf(data)
        case _:
            raise PlaylistFileError(path.name)
    result = PlaylistFile(_one_line(name)[:_MAX_NAME].strip() or _one_line(path.stem) or "Playlist")
    for entry in entries:
        song = _local_path(entry, path.parent)
        if song is None:
            result.other.append(entry)
        else:
            result.songs.append(song)
    return result


def _decode(data: bytes) -> str:
    """UTF-8, or the Windows code page older players wrote .m3u and .pls in."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def _parse_m3u(text: str) -> tuple[str, list[str]]:
    name, entries = "", []
    for line in map(str.strip, text.splitlines()):
        if line.upper().startswith("#PLAYLIST:"):
            name = line[len("#PLAYLIST:"):]
        elif line and not line.startswith("#"):
            entries.append(line)
    return name, entries


def _parse_pls(text: str) -> tuple[str, list[str]]:
    if "[playlist]" not in text.lower():
        raise PlaylistFileError("no [playlist] section")
    # [ \t], not \s: \s also matches line breaks, and a file of blank lines then
    # takes minutes.
    files = re.findall(
        r"^[ \t]*File([0-9]{1,9})[ \t]*=(.*)$", text, re.IGNORECASE | re.MULTILINE
    )
    ordered = sorted(files, key=lambda item: int(item[0]))
    return "", [value.strip() for _, value in ordered if value.strip()]


def _parse_xspf(data: bytes) -> tuple[str, list[str]]:
    # XSPF needs no DOCTYPE, and refusing one shuts out entity attacks. UTF-16
    # cannot hide one: its zero bytes were refused before this.
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise PlaylistFileError("DOCTYPE in XSPF")
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, LookupError, ValueError) as exc:
        raise PlaylistFileError(str(exc)) from exc
    if root.tag.rpartition("}")[2] != "playlist":
        raise PlaylistFileError("no playlist element")
    entries = [
        (location.text or "").strip()
        for location in root.iterfind("{*}trackList/{*}track/{*}location")
    ]
    # Locations are web-style addresses; decode the ones with no scheme here.
    entries = [e if _ADDRESS.match(e) else unquote(e) for e in entries if e]
    return root.findtext("{*}title") or "", entries


def _local_path(entry: str, folder: Path) -> Path | None:
    """Where `entry` points on this computer, or None when it does not."""
    if _ADDRESS.match(entry):
        try:
            address = urlsplit(entry)
        except ValueError:
            return None
        if address.scheme.lower() != "file":
            return None
        entry = url2pathname(address.path)
        if address.netloc.lower() not in ("", "localhost"):
            if os.name != "nt":
                return None  # a file on another computer
            entry = f"//{address.netloc}{entry}"
    if not entry or _NUL in entry:
        return None
    path = folder / entry
    if "\\" in entry and not os.path.exists(path):
        # Written on Windows, read elsewhere.
        path = folder / entry.replace("\\", "/")
    return path


# --- writing ----------------------------------------------------------------


def write_playlist_file(
    path: Path, name: str, songs: Iterable[tuple[Path, Track | None]]
) -> list[Path]:
    """Write `songs` (each with its Track, or None when it is not in the
    library) in the format `path`'s ending names. Returns the songs left out
    because the format cannot hold their file name. Raises OSError."""
    kept, left_out = [], []
    suffix = path.suffix.lower()
    for song, track in songs:
        fits = suffix == ".xspf" or _fits_a_line(song)
        (kept if fits else left_out).append((song, track))
    match suffix:
        case ".m3u" | ".m3u8":
            text = _render_m3u(name, kept)
        case ".pls":
            text = _render_pls(kept)
        case ".xspf":
            text = _render_xspf(name, kept)
        case _:
            raise ValueError(f"not a playlist file name: {path.name}")
    atomic_write_text(path, text)
    return [song for song, _ in left_out]


def _fits_a_line(song: Path) -> bool:
    """False for a file name with a line break in it, or one that is not text."""
    try:
        str(song).encode("utf-8")
    except UnicodeEncodeError:
        return False
    return len(str(song).splitlines()) == 1


def _label(song: Path, track: Track | None) -> str:
    title = _track_title(track, song)
    artist = _track_artist(track)
    return _one_line(f"{artist} - {title}" if artist else title)


def _one_line(text: str) -> str:
    """`text` with line breaks as spaces and other unprintable characters gone."""
    return "".join(c for c in " ".join(text.split()) if c.isprintable())


def _render_m3u(name: str, songs: list[tuple[Path, Track | None]]) -> str:
    lines = ["#EXTM3U", f"#PLAYLIST:{_one_line(name)}"]
    for song, track in songs:
        lines += [f"#EXTINF:{_track_duration_seconds(track)},{_label(song, track)}", str(song)]
    return "\n".join(lines) + "\n"


def _render_pls(songs: list[tuple[Path, Track | None]]) -> str:
    lines = ["[playlist]"]
    for number, (song, track) in enumerate(songs, start=1):
        lines += [
            f"File{number}={song}",
            f"Title{number}={_label(song, track)}",
            # -1 is the format's "not known".
            f"Length{number}={_track_duration_seconds(track) or -1}",
        ]
    return "\n".join([*lines, f"NumberOfEntries={len(songs)}", "Version=2"]) + "\n"


def _render_xspf(name: str, songs: list[tuple[Path, Track | None]]) -> str:
    root = ET.Element("playlist", {"version": "1", "xmlns": _XSPF})
    ET.SubElement(root, "title").text = _one_line(name)
    track_list = ET.SubElement(root, "trackList")
    for song, track in songs:
        item = ET.SubElement(track_list, "track")
        ET.SubElement(item, "location").text = song.as_uri()
        ET.SubElement(item, "title").text = _one_line(_track_title(track, song))
        if artist := _track_artist(track):
            ET.SubElement(item, "creator").text = _one_line(artist)
        if seconds := _track_duration_seconds(track):
            ET.SubElement(item, "duration").text = str(seconds * 1000)  # milliseconds
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"
