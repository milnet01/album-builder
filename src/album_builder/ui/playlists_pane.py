"""PlaylistsPane - the saved-playlists surface in the Player tab (Spec 17, Phase D).

Two stacked list views: the playlists (top, inline-renamable) and the selected
playlist's tracks (below), plus an action row. The pane emits *intent* signals
only - it performs no store mutation and pops no confirm/prompt dialog itself
(those live in MainWindow, mirroring the `AlbumSwitcher.delete_requested ->
MainWindow._on_delete_album` split). Re-render is driven by
`PlaylistStore.changed -> set_playlists`.

Spec 29: once a `PlayHistory` is set, three built-in rows - Favourites,
Recently played, Most played - sit above the user's playlists. They carry a
`SmartList` under their own role and never a store id, so the id-carrying
signals never fire for them; Play emits `smart_play_requested` instead.

Spec 31: once a `SmartPlaylistStore` is set, the user's smart playlists sit
between those three and the ordinary playlists. Each carries its id under
`_SMART_ID_ROLE` (never `_ID_ROLE`), so they get their own signals; their
rules set the order, so Up, Down and Remove stay off. A row this build cannot
read shows greyed and can only be deleted.

Track rows resolve through a stashed `Library`: a present track shows its title,
a path not in the library shows "<basename> (missing)" and is never dropped. The
library may be `None` before the first `set_library` (it is a frozen dataclass
with a required `folder`, so it can't be cheaply constructed empty); while `None`
every track renders "(missing)" rather than crashing.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPalette
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStyledItemDelegate,
    QVBoxLayout,
)

from album_builder.domain.library import Library
from album_builder.domain.playlist import Playlist
from album_builder.domain.smart_playlist import UnreadableSmartPlaylist
from album_builder.domain.track import Track
from album_builder.i18n import N_, tr
from album_builder.services.play_history import SmartList
from album_builder.ui.theme import Glyphs

if TYPE_CHECKING:
    from album_builder.services.play_history import PlayHistory
    from album_builder.services.smart_playlist_store import SmartPlaylistStore

_ID_ROLE = Qt.ItemDataRole.UserRole
_SMART_ROLE = Qt.ItemDataRole.UserRole + 1
_SMART_ID_ROLE = Qt.ItemDataRole.UserRole + 2  # Spec 31 smart playlist id
_EDIT_NAME_ROLE = Qt.ItemDataRole.UserRole + 3  # the name an inline edit starts from

# Spec 29 §4.4: the built-in rows, in display order.
_BUILT_IN_NAMES = (
    (SmartList.FAVOURITES, N_("{icon} Favourites")),
    (SmartList.RECENTLY_PLAYED, N_("{icon} Recently played")),
    (SmartList.MOST_PLAYED, N_("{icon} Most played")),
)


class _NameDelegate(QStyledItemDelegate):
    """Starts an inline rename from `_EDIT_NAME_ROLE` where a row sets it, so a
    smart row's edit box holds its name without the glyph (Spec 31 §4.5)."""

    def setEditorData(self, editor, index) -> None:
        name = index.data(_EDIT_NAME_ROLE)
        if name is None:
            super().setEditorData(editor, index)
        else:
            editor.setText(name)


class PlaylistsPane(QFrame):
    # `pyqtSignal(object)` payloads with the type in a trailing comment - the
    # codebase idiom (avoids PyQt's dataclass auto-conversion fragility).
    play_requested = pyqtSignal(object)           # playlist id
    create_requested = pyqtSignal()               # New clicked (MainWindow prompts)
    rename_committed = pyqtSignal(object, str)    # (id, new name) from inline edit
    delete_requested = pyqtSignal(object)         # id
    move_track_requested = pyqtSignal(object, int, int)  # (id, from, to)
    remove_track_requested = pyqtSignal(object, int)     # (id, index)
    smart_play_requested = pyqtSignal(object)    # Type: list[Track], the shown songs
    # Spec 31: smart playlists, which never reach PlaylistStore.
    create_smart_requested = pyqtSignal()
    edit_smart_requested = pyqtSignal(object)            # smart id
    rename_smart_committed = pyqtSignal(object, str)     # (smart id, new name)
    delete_smart_requested = pyqtSignal(object)          # smart id

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Pane")

        self._playlists: list[Playlist] = []
        self._library: Library | None = None
        # Spec 29: None until set_play_history; then the built-in rows show.
        self._history: PlayHistory | None = None
        # Spec 31: None until set_smart_store; then the smart rows show.
        self._smart_store: SmartPlaylistStore | None = None
        self._auto_tracks: list[Track] = []
        # Set when a move/remove intent is emitted so the *next* set_playlists
        # re-render lands the track selection on the moved/removed slot (the
        # keyboard-reorder path). None => preserve the track row by index.
        self._pending_track_row: int | None = None
        # Guards the itemChanged rename signal and _render_tracks during a
        # programmatic rebuild (setText fires itemChanged; clearing fires
        # currentRowChanged).
        self._rebuilding = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        # --- Playlists (top) ------------------------------------------------
        pl_header = QHBoxLayout()
        pl_header.addWidget(QLabel(tr("Playlists"), objectName="PaneTitle"))
        pl_header.addStretch(1)
        self.btn_new = QPushButton(tr("New"))
        self.btn_new.setAccessibleName(tr("New playlist"))
        self.btn_delete = QPushButton(tr("Delete"))
        self.btn_delete.setAccessibleName(tr("Delete playlist"))
        self.btn_new_smart = QPushButton(tr("New smart"))
        self.btn_new_smart.setAccessibleName(tr("New smart playlist"))
        self.btn_edit_rules = QPushButton(tr("Edit rules"))
        self.btn_edit_rules.setAccessibleName(tr("Edit smart playlist rules"))
        self.btn_new_smart.setVisible(False)  # shown by set_smart_store
        self.btn_edit_rules.setVisible(False)
        for b in (self.btn_new, self.btn_new_smart, self.btn_edit_rules, self.btn_delete):
            pl_header.addWidget(b)
        layout.addLayout(pl_header)

        self.playlists_list = QListWidget()
        self.playlists_list.setObjectName("PlaylistsList")
        self.playlists_list.setAccessibleName(tr("Saved playlists"))
        # Rename is an inline double-click edit committing rename_committed.
        self.playlists_list.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked)
        self.playlists_list.setItemDelegate(_NameDelegate(self.playlists_list))
        self.playlists_list.currentRowChanged.connect(self._on_playlist_row_changed)
        self.playlists_list.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.playlists_list)

        # --- Tracks (below) -------------------------------------------------
        tr_header = QHBoxLayout()
        tr_header.addWidget(QLabel(tr("Tracks"), objectName="PaneTitle"))
        tr_header.addStretch(1)
        self.btn_play = QPushButton(tr("{icon} Play", icon=Glyphs.PLAY))
        self.btn_play.setAccessibleName(tr("Play playlist"))
        self.btn_track_up = QPushButton(Glyphs.UP)
        self.btn_track_up.setAccessibleName(tr("Move track up"))
        self.btn_track_down = QPushButton(Glyphs.DOWN)
        self.btn_track_down.setAccessibleName(tr("Move track down"))
        self.btn_track_remove = QPushButton(tr("Remove"))
        self.btn_track_remove.setAccessibleName(tr("Remove track from playlist"))
        # Glyph-only arrows stay narrow so the pane fits a 1280 px screen
        # (MUSI-0381).
        for b in (self.btn_track_up, self.btn_track_down):
            b.setProperty("glyphButton", True)
            b.setFixedWidth(28)
        for b in (self.btn_play, self.btn_track_up, self.btn_track_down, self.btn_track_remove):
            tr_header.addWidget(b)
        layout.addLayout(tr_header)

        self.tracks_list = QListWidget()
        self.tracks_list.setObjectName("PlaylistTracksList")
        self.tracks_list.setAccessibleName(tr("Playlist tracks"))
        self.tracks_list.currentRowChanged.connect(lambda _row: self._update_buttons())
        layout.addWidget(self.tracks_list)

        self.btn_new.clicked.connect(self.create_requested.emit)
        self.btn_new_smart.clicked.connect(self.create_smart_requested.emit)
        self.btn_edit_rules.clicked.connect(self._on_edit_rules_clicked)
        self.btn_delete.clicked.connect(self._on_delete_clicked)
        self.btn_play.clicked.connect(self._on_play_clicked)
        self.btn_track_up.clicked.connect(lambda: self._on_move_track(-1))
        self.btn_track_down.clicked.connect(lambda: self._on_move_track(+1))
        self.btn_track_remove.clicked.connect(self._on_remove_track)

        self._update_buttons()

    # --- public API ---------------------------------------------------------

    def set_playlists(self, playlists: list[Playlist]) -> None:
        """Render one row per playlist by name, preserving the selection by id.

        If the previously-selected id is gone (e.g. just deleted), select the
        first ordinary playlist, or nothing when there is none (TC-17-27)."""
        prev_id = self.current_playlist_id()
        prev_smart = self.current_smart_list()
        prev_smart_id = self.current_smart_id()
        self._playlists = list(playlists)

        self._rebuilding = True
        self.playlists_list.clear()
        if self._history is not None:
            for which, name in _BUILT_IN_NAMES:
                item = QListWidgetItem(tr(name, icon=Glyphs.AUTO_LIST))
                item.setData(_SMART_ROLE, which)
                item.setToolTip(tr("Fills itself from what you play"))
                # Not editable: the default flags lack ItemIsEditable.
                self.playlists_list.addItem(item)
        if self._smart_store is not None:
            for spl in self._smart_store.playlists():
                self.playlists_list.addItem(self._smart_item(spl))
        first_playlist = self.playlists_list.count()
        for pl in self._playlists:
            item = QListWidgetItem(pl.name)
            item.setData(_ID_ROLE, pl.id)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
            self.playlists_list.addItem(item)
        if prev_smart is not None:
            target = self._row_with(_SMART_ROLE, prev_smart)
        elif prev_smart_id is not None:
            target = self._row_with(_SMART_ID_ROLE, prev_smart_id)
        else:
            target = self._row_with(_ID_ROLE, prev_id)
        if target < 0 and self._playlists:
            target = first_playlist  # prior selection gone: the first playlist
        self.playlists_list.setCurrentRow(target)
        self._rebuilding = False

        self._render_tracks()

    def select_playlist(self, playlist_id: str) -> None:
        """Select a saved playlist's row; an unknown id changes nothing."""
        row = self._row_with(_ID_ROLE, playlist_id)
        if row >= 0:
            self.playlists_list.setCurrentRow(row)

    def set_library(self, library: Library) -> None:
        """Stash the track resolver and re-render (flips "(missing)" rows back to
        titles when a rescan restores a file). TC-17-17."""
        self._library = library
        self._render_tracks()

    def set_play_history(self, history: PlayHistory) -> None:
        """Spec 29: show the built-in rows, refreshed on every change."""
        self._history = history
        history.changed.connect(self._on_history_changed)
        self.set_playlists(self._playlists)

    def set_smart_store(self, store: SmartPlaylistStore) -> None:
        """Spec 31: show the smart playlists, re-rendered on every change."""
        self._smart_store = store
        store.changed.connect(lambda: self.set_playlists(self._playlists))
        self.btn_new_smart.setVisible(True)
        self.btn_edit_rules.setVisible(True)
        self.set_playlists(self._playlists)

    def current_smart_id(self) -> str | None:
        item = self.playlists_list.currentItem()
        return None if item is None else item.data(_SMART_ID_ROLE)

    def current_playlist_id(self) -> str | None:
        item = self.playlists_list.currentItem()
        return None if item is None else item.data(_ID_ROLE)

    def current_smart_list(self) -> SmartList | None:
        item = self.playlists_list.currentItem()
        return None if item is None else item.data(_SMART_ROLE)

    def shown_songs(self) -> tuple[str, list[Path]] | None:
        """The selected list's name and songs, whichever kind it is, or None."""
        item = self.playlists_list.currentItem()
        if item is None:
            return None
        playlist = self._current_playlist()
        if playlist is not None:
            return playlist.name, list(playlist.track_paths)
        name = item.data(_EDIT_NAME_ROLE) or item.text().removeprefix(Glyphs.AUTO_LIST).strip()
        return name, [track.path for track in self._worked_out_songs()]

    # --- rendering ----------------------------------------------------------

    def _render_tracks(self) -> None:
        if self._rebuilding:
            return
        pl = self._current_playlist()

        if self._pending_track_row is not None:
            desired = self._pending_track_row
            self._pending_track_row = None
        else:
            desired = self.tracks_list.currentRow()

        self.tracks_list.clear()
        self._auto_tracks = self._worked_out_songs()
        for track in self._auto_tracks:
            self.tracks_list.addItem(QListWidgetItem(track.title))
        if pl is not None:
            for path in pl.track_paths:
                self.tracks_list.addItem(QListWidgetItem(self._track_label(path)))

        n = self.tracks_list.count()
        row = -1 if (n == 0 or desired < 0) else min(desired, n - 1)
        self.tracks_list.setCurrentRow(row)
        self._update_buttons()

    def _track_label(self, path: Path) -> str:
        if self._library is not None:
            track = self._library.find(path)
            if track is not None:
                return track.title
        return tr("{name} (missing)", name=Path(path).name)

    def _update_buttons(self) -> None:
        has_pl = self.current_playlist_id() is not None
        smart_id = self.current_smart_id()
        readable_smart = smart_id is not None and not self._is_unreadable(smart_id)
        self.btn_delete.setEnabled(has_pl or smart_id is not None)
        self.btn_edit_rules.setEnabled(readable_smart)
        # A built-in row plays too; it is never deleted, reordered or edited.
        # A smart row plays and is deleted, but its rules set the order.
        self.btn_play.setEnabled(
            has_pl or readable_smart or self.current_smart_list() is not None
        )

        row = self.tracks_list.currentRow()
        n = self.tracks_list.count()
        has_track = has_pl and n > 0 and row >= 0
        self.btn_track_remove.setEnabled(has_track)
        self.btn_track_up.setEnabled(has_track and row > 0)
        self.btn_track_down.setEnabled(has_track and row < n - 1)

    # --- helpers ------------------------------------------------------------

    def _current_playlist(self) -> Playlist | None:
        pl_id = self.current_playlist_id()
        if pl_id is None:
            return None
        return next((pl for pl in self._playlists if pl.id == pl_id), None)

    def _row_with(self, role: int, value: object) -> int:
        """The first row whose `role` data equals `value`, or -1."""
        if value is None:
            return -1
        for row in range(self.playlists_list.count()):
            if self.playlists_list.item(row).data(role) == value:
                return row
        return -1

    def _smart_item(self, spl) -> QListWidgetItem:
        """A Spec 31 smart row: glyph-prefixed, renamable, or greyed if unreadable."""
        if isinstance(spl, UnreadableSmartPlaylist):
            name = spl.name or tr("Unreadable smart playlist")
            item = QListWidgetItem(f"{Glyphs.AUTO_LIST} {name}")
            item.setToolTip(tr("This smart playlist can't be read by this version"))
            item.setForeground(self.playlists_list.palette().color(
                QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text))
            font = item.font()
            font.setItalic(True)
            item.setFont(font)
        else:
            item = QListWidgetItem(f"{Glyphs.AUTO_LIST} {spl.name}")
            item.setData(_EDIT_NAME_ROLE, spl.name)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        item.setData(_SMART_ID_ROLE, spl.id)
        return item

    def _is_unreadable(self, smart_id: str) -> bool:
        return self._smart_store is not None and any(
            isinstance(p, UnreadableSmartPlaylist) and p.id == smart_id
            for p in self._smart_store.playlists()
        )

    def _worked_out_songs(self) -> list[Track]:
        """The selected built-in list's or smart playlist's songs, now."""
        which = self.current_smart_list()
        if which is not None and self._history is not None:
            return self._history.smart_list(which)
        smart_id = self.current_smart_id()
        if smart_id is not None and self._smart_store is not None:
            return self._smart_store.songs(smart_id)
        return []

    # --- signal adapters ----------------------------------------------------

    def _on_playlist_row_changed(self, _row: int) -> None:
        if self._rebuilding:
            return
        self._render_tracks()

    def _on_history_changed(self) -> None:
        if self.current_smart_list() is not None or self.current_smart_id() is not None:
            self._render_tracks()

    def _on_item_changed(self, item: QListWidgetItem) -> None:
        if self._rebuilding:
            return
        if item.data(_SMART_ID_ROLE) is not None:
            self.rename_smart_committed.emit(item.data(_SMART_ID_ROLE), item.text())
        elif item.data(_ID_ROLE) is not None:
            self.rename_committed.emit(item.data(_ID_ROLE), item.text())

    def _on_delete_clicked(self) -> None:
        pl_id = self.current_playlist_id()
        smart_id = self.current_smart_id()
        if pl_id is not None:
            self.delete_requested.emit(pl_id)
        elif smart_id is not None:
            self.delete_smart_requested.emit(smart_id)

    def _on_edit_rules_clicked(self) -> None:
        smart_id = self.current_smart_id()
        if smart_id is not None and not self._is_unreadable(smart_id):
            self.edit_smart_requested.emit(smart_id)

    def _on_play_clicked(self) -> None:
        if self.current_smart_list() is not None:
            self.smart_play_requested.emit(list(self._auto_tracks))
            return
        smart_id = self.current_smart_id()
        if smart_id is not None:
            if self._is_unreadable(smart_id):
                return
            # Spec 31 §4.5: work the songs out again, show them, play them.
            self._render_tracks()
            self.smart_play_requested.emit(list(self._auto_tracks))
            return
        pl_id = self.current_playlist_id()
        if pl_id is not None:
            self.play_requested.emit(pl_id)

    def _on_move_track(self, delta: int) -> None:
        pl_id = self.current_playlist_id()
        row = self.tracks_list.currentRow()
        to = row + delta
        if pl_id is not None and row >= 0 and 0 <= to < self.tracks_list.count():
            self._pending_track_row = to  # selection follows the moved track
            self.move_track_requested.emit(pl_id, row, to)

    def _on_remove_track(self) -> None:
        pl_id = self.current_playlist_id()
        row = self.tracks_list.currentRow()
        if pl_id is not None and row >= 0:
            # Selection lands on the entry now at the removed index (or the new
            # last row if the last entry was removed - clamped in _render_tracks).
            self._pending_track_row = row
            self.remove_track_requested.emit(pl_id, row)
