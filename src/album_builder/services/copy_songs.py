"""Copy the songs of an album or playlist to a USB stick or phone folder (MUSI-0423).

The songs go into a new folder, numbered in play order, with a playlist file
beside them. Only that new folder is ever written: the song files are read and
never changed, and nothing already at the destination is replaced. A copy that
is stopped, or that fails part-way, removes what it made.
"""

from __future__ import annotations

import logging
import os
import shutil
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from album_builder.domain.track import Track
from album_builder.services.export import (
    PLAYLIST_FILENAME,
    _ext_for_symlink,
    _track_title,
    sanitise_title,
)
from album_builder.services.playlist_files import write_playlist_file

logger = logging.getLogger(__name__)

_CHUNK = 1 << 20
_FALLBACK_NAME = "Album Builder"


@dataclass(frozen=True)
class CopyResult:
    folder: Path | None = None  # None when nothing was kept
    copied: int = 0
    left_out: tuple[str, ...] = ()  # file names of songs that could not be read
    error: str = ""  # why the copy stopped, when it failed
    no_room: bool = False
    cancelled: bool = False
    leftover: Path | None = None  # a stopped or failed copy that could not be removed


class _Cancelled(Exception):
    pass


def copy_songs(
    name: str,
    songs: Iterable[tuple[Path, Track | None]],
    destination: Path,
    *,
    should_stop: Callable[[], bool] = lambda: False,
    progress: Callable[[int], None] = lambda _done: None,
) -> CopyResult:
    """Copy `songs` (each with its Track, or None when it is not in the library)
    into a new folder called `name` inside `destination`.

    `should_stop` is polled during each song; `progress` hears how many songs
    are finished with."""
    songs = list(songs)
    size = 0
    for path, _track in songs:
        try:
            size += path.stat().st_size
        except OSError:
            pass  # reported when its turn to be copied comes
    try:
        if size > shutil.disk_usage(destination).free:
            return CopyResult(no_room=True)
        folder = _new_folder(destination, name)
    except OSError as exc:
        return CopyResult(error=str(exc))

    made: list[Path] = []
    copied: list[tuple[Path, Track | None]] = []
    left_out: list[str] = []
    digits = max(2, len(str(len(songs))))
    try:
        for number, (path, track) in enumerate(songs, start=1):
            target = folder / f"{number:0{digits}d} - {_song_name(path, track)}"
            if _copy_file(path, target, made, should_stop):
                copied.append((Path(target.name), track))
            else:
                left_out.append(path.name)
            progress(number)
        if copied:
            made.append(folder / PLAYLIST_FILENAME)
            write_playlist_file(made[-1], name, copied)
        if should_stop():  # asked during the last song's slow final write
            raise _Cancelled
        if copied:
            return CopyResult(folder=folder, copied=len(copied), left_out=tuple(left_out))
        return CopyResult(left_out=tuple(left_out), leftover=_remove(folder, made))
    except _Cancelled:
        return CopyResult(cancelled=True, leftover=_remove(folder, made))
    except Exception as exc:  # whatever went wrong, clear up before saying so
        logger.warning("copy songs: stopped: %s", exc, exc_info=True)
        return CopyResult(
            error=str(exc) or type(exc).__name__, leftover=_remove(folder, made)
        )


def _song_name(path: Path, track: Track | None) -> str:
    """The copy's file name after its number."""
    title = _track_title(track, path)
    if title == path.name:  # an untagged song's title is its file name
        title = path.stem
    title = sanitise_title(_plain(title)) or "track"
    return title + _plain(_ext_for_symlink(path.suffix))


def _plain(text: str) -> str:
    """`text` on one line, with any part that is not real text as "_"."""
    return " ".join(text.encode("utf-8", "replace").decode("utf-8").replace("?", "_").split())


def _new_folder(destination: Path, name: str) -> Path:
    """Make `name` inside `destination`, or "name (N)" when that is taken."""
    # A USB stick's file system refuses a name ending in a space or a dot.
    base = sanitise_title(name).rstrip(" .") or _FALLBACK_NAME
    number = 1
    while True:
        folder = destination / (base if number == 1 else f"{base} ({number})")
        try:
            folder.mkdir()
            return folder
        except FileExistsError:
            number += 1


def _copy_file(
    source: Path, target: Path, made: list[Path], should_stop: Callable[[], bool]
) -> bool:
    """Copy one song and add `target` to `made`. False when `source` cannot be
    read; raises OSError when `target` cannot be written."""
    try:
        reader = source.open("rb")
    except OSError as exc:
        logger.warning("copy songs: cannot read %s: %s", source, exc)
        return False
    with reader, target.open("xb") as writer:
        made.append(target)
        while True:
            if should_stop():
                raise _Cancelled
            try:
                chunk = reader.read(_CHUNK)
            except OSError as exc:
                logger.warning("copy songs: cannot read %s: %s", source, exc)
                break
            if not chunk:
                # On the stick before the app says so: people unplug these.
                writer.flush()
                os.fsync(writer.fileno())
                return True
            writer.write(chunk)
    target.unlink()
    return False


def _remove(folder: Path, made: Iterable[Path]) -> Path | None:
    """Delete the files this copy made, then its folder. Returns the folder when
    it could not be removed: unplugged, or holding something else by now."""
    for path in made:
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            logger.warning("copy songs: could not remove %s: %s", path, exc)
    try:
        folder.rmdir()
    except OSError as exc:
        logger.warning("copy songs: could not remove %s: %s", folder, exc)
        return folder
    return None


class CopySongsWorker(QThread):
    """Runs copy_songs off the ui thread and emits `done(CopyResult)` once."""

    done = pyqtSignal(object)  # Type: CopyResult
    progressed = pyqtSignal(int)  # songs finished with

    def __init__(
        self, name: str, songs: Iterable[tuple[Path, Track | None]], destination: Path, parent=None,
    ) -> None:
        super().__init__(parent)
        self._name = name
        self._songs = list(songs)
        self._destination = destination

    def run(self) -> None:
        try:
            result = copy_songs(
                self._name, self._songs, self._destination,
                should_stop=self.isInterruptionRequested, progress=self.progressed.emit,
            )
        except Exception as exc:  # nothing may escape a thread's run()
            logger.exception("copy songs failed")
            result = CopyResult(error=str(exc) or type(exc).__name__)
        self.done.emit(result)
