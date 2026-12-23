"""Per-key debounced writer.

Use to collapse a burst of UI mutations into one disk write per quiet
window (Spec 10: 250 ms). Keys are arbitrary hashable values - the
intended convention is the album UUID for `album.json` writes and the
literal string `"state"` for the global `state.json`.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Hashable

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

logger = logging.getLogger(__name__)


class DebouncedWriter(QObject):
    failed = pyqtSignal(str)  # a write failed; it stays pending for flush_all

    def __init__(self, *, idle_ms: int = 250, parent: QObject | None = None):
        super().__init__(parent)
        self._idle_ms = idle_ms
        self._timers: dict[Hashable, QTimer] = {}
        self._pending: dict[Hashable, Callable[[], None]] = {}

    def schedule(self, key: Hashable, fn: Callable[[], None]) -> None:
        self._pending[key] = fn  # last writer wins for the same key
        timer = self._timers.get(key)
        if timer is None:
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda k=key: self._fire(k))
            self._timers[key] = timer
        timer.start(self._idle_ms)

    def _fire(self, key: Hashable) -> None:
        fn = self._pending.pop(key, None)
        # L3-M4: drop the timer entry too, so `_timers` bounds itself to
        # active-burst keys instead of accumulating one entry per distinct
        # key the writer has ever seen. The next schedule() for `key`
        # reconstructs a fresh QTimer; cost is one QTimer ctor per quiet
        # window per key, which is well below the 250 ms idle floor.
        self._dispose_timer(key)
        if fn is None:
            return
        try:
            fn()
        except Exception as exc:
            # Spec 10 §Errors: "Disk full -> toast and retry on next mutation."
            # The window shows the toast from `failed`. Kept pending, so quitting
            # tries once more too, unless fn itself scheduled a newer write.
            logger.exception("DebouncedWriter callback failed for key=%r", key)
            self._pending.setdefault(key, fn)
            self.failed.emit(str(exc))

    def cancel(self, key: Hashable) -> None:
        """Drop a pending callback for ``key`` without firing it.

        Used by callers that move/rename the resource the queued callback
        targets, e.g. AlbumStore.delete() before moving a folder to .trash —
        the queued ``save_album(folder, album)`` would otherwise fire into
        the trashed location after the move (L5-M3).
        """
        self._dispose_timer(key)
        self._pending.pop(key, None)

    def _dispose_timer(self, key: Hashable) -> None:
        """Stop and drop `key`'s timer, if any (shared by fire and cancel)."""
        timer = self._timers.pop(key, None)
        if timer is not None:
            timer.stop()
            timer.deleteLater()

    def flush_all(self) -> None:
        for key in list(self._pending):
            self._fire(key)
