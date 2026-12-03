"""SmartPlaylistStore - smart playlists over smart_playlists.json (Spec 31 §4.4).

Owns the in-memory list, in file order. Every change emits `changed` and
schedules a debounced write, as `PlaylistStore` does. A corrupt file starts
empty and is renamed to `.corrupt.bak` on the first save; a file from a newer
app starts empty and is never written. An absent file starts with the two
starter playlists. Songs are worked out on each call, from the current
library and play history, so nothing here can go stale.
"""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from album_builder.domain import smart_playlist as rules
from album_builder.domain.smart_playlist import (
    Field,
    Op,
    Order,
    Rule,
    SmartPlaylist,
    UnreadableSmartPlaylist,
)
from album_builder.domain.track import Track
from album_builder.i18n import tr
from album_builder.persistence.debounce import DebouncedWriter
from album_builder.persistence.schema import SchemaTooNewError, UnreadableSchemaError
from album_builder.persistence.smart_playlist_io import (
    SMART_FILE,
    load_smart_playlists,
    save_smart_playlists,
    smart_playlists_path,
)
from album_builder.services.library_watcher import LibraryWatcher
from album_builder.services.play_history import PlayHistory

logger = logging.getLogger(__name__)

_SAVE_KEY = "smart_playlists"

AnySmart = SmartPlaylist | UnreadableSmartPlaylist


def _starters() -> list[SmartPlaylist]:
    """Spec 31 §4.4. Names are translated once, here, and stored as text."""
    return [
        SmartPlaylist(uuid.uuid4().hex, tr("Never played"), True,
                      (Rule(Field.PLAYS, Op.IS, 0),), Order(Field.TITLE), None),
        SmartPlaylist(uuid.uuid4().hex, tr("Recently added"), True,
                      (Rule(Field.DATE_ADDED, Op.IN_LAST_DAYS, 30),),
                      Order(Field.DATE_ADDED, descending=True), None),
    ]


class SmartPlaylistStore(QObject):
    changed = pyqtSignal()

    def __init__(
        self,
        project_root: Path,
        library_watcher: LibraryWatcher,
        history: PlayHistory,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._root = Path(project_root)
        self._watcher = library_watcher
        self._history = history
        self._writer = DebouncedWriter(parent=self)
        self._corrupt_backed_up = False
        self.load_failed = False
        self.read_only = False
        self._playlists: list[AnySmart] = []
        try:
            loaded = load_smart_playlists(self._root)
        except SchemaTooNewError as exc:
            # Spec 10 §Schema versioning: don't crash, don't overwrite.
            logger.warning("%s is from a newer app (%s); not saving", SMART_FILE, exc)
            self.read_only = True
        except (json.JSONDecodeError, UnreadableSchemaError, OSError) as exc:
            logger.warning("%s unreadable (%s); starting empty", SMART_FILE, exc)
            self.load_failed = True
        else:
            if loaded is None:
                self._playlists = _starters()
                self._schedule_save()
            else:
                self._playlists = loaded

    # --- reads --------------------------------------------------------------

    def playlists(self) -> list[AnySmart]:
        return list(self._playlists)

    def songs(self, playlist_id: str) -> list[Track]:
        """The stored playlist's songs now; [] for an unreadable entry."""
        pl = self._locate(playlist_id)
        return [] if isinstance(pl, UnreadableSmartPlaylist) else self.songs_for(pl)

    def songs_for(self, pl: SmartPlaylist) -> list[Track]:
        """The songs `pl` would hold now, whether or not it is saved."""
        candidates = ((t, self._history.stats_for(t))
                      for t in self._watcher.library().tracks)
        return rules.songs(pl, candidates, datetime.now(UTC))

    # --- writes -------------------------------------------------------------

    def create(self, pl: SmartPlaylist) -> None:
        self._playlists.append(pl)
        self._commit()

    def update(self, pl: SmartPlaylist) -> None:
        """Replace the entry with `pl.id`. Raises ValueError on an unreadable one."""
        index = self._playlists.index(self._readable(pl.id))
        self._playlists[index] = pl
        self._commit()

    def rename(self, playlist_id: str, name: str) -> None:
        """Raises ValueError on a name empty after strip, or an unreadable entry."""
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("smart playlist name is empty")
        self.update(replace(self._readable(playlist_id), name=cleaned))

    def delete(self, playlist_id: str) -> None:
        self._playlists.remove(self._locate(playlist_id))
        self._commit()

    def flush(self) -> None:
        """Write any pending change now (closeEvent, tests)."""
        self._writer.flush_all()

    # --- internals ----------------------------------------------------------

    def _locate(self, playlist_id: str) -> AnySmart:
        for pl in self._playlists:
            if pl.id == playlist_id:
                return pl
        raise KeyError(playlist_id)

    def _readable(self, playlist_id: str) -> SmartPlaylist:
        pl = self._locate(playlist_id)
        if isinstance(pl, UnreadableSmartPlaylist):
            raise ValueError("this smart playlist can't be read by this version")
        return pl

    def _commit(self) -> None:
        self._schedule_save()
        self.changed.emit()

    def _schedule_save(self) -> None:
        if not self.read_only:
            self._writer.schedule(_SAVE_KEY, self._do_save)

    def _do_save(self) -> None:
        if self.load_failed and not self._corrupt_backed_up:
            self._backup_corrupt_file()
        save_smart_playlists(self._root, self._playlists)

    def _backup_corrupt_file(self) -> None:
        """Keep the unreadable original as `.corrupt.bak` before the first
        overwrite. One-shot, best-effort, as PlayHistory does."""
        self._corrupt_backed_up = True
        path = smart_playlists_path(self._root)
        if not path.exists():
            return
        try:
            path.replace(path.with_name(SMART_FILE + ".corrupt.bak"))
        except OSError as exc:
            logger.warning("could not back up corrupt %s: %s", path, exc)
