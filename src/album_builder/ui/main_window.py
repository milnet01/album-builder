"""Main window - top bar + three-pane horizontal splitter, wired to
AlbumStore + LibraryWatcher + AppState (Phase 2) + Player (Phase 3A)."""

from __future__ import annotations

import logging
import os
import threading
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path
from uuid import UUID

from PyQt6.QtCore import QEvent, QRect, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import (
    QAction,
    QActionGroup,
    QDesktopServices,
    QGuiApplication,
    QKeySequence,
    QShortcut,
)
from PyQt6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QDateTimeEdit,
    QDialog,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from album_builder import i18n
from album_builder.domain.album import AlbumStatus
from album_builder.domain.library import SUPPORTED_EXTENSIONS, Library
from album_builder.domain.lyric_draft import TimingDraft
from album_builder.domain.lyrics import Lyrics
from album_builder.domain.play_queue import QueueSnapshot
from album_builder.domain.smart_playlist import SmartPlaylist
from album_builder.domain.track import Track
from album_builder.i18n import tr
from album_builder.persistence.lrc_io import read_lrc, write_edited_lrc
from album_builder.persistence.settings import (
    AudioSettings,
    ReplayGainSettings,
    read_audio,
    read_replaygain,
    read_ui,
    write_audio,
    write_replaygain,
    write_tracks_folder,
    write_ui,
)
from album_builder.persistence.state_io import TAB_NAMES, AppState, WindowState, save_state
from album_builder.services.add_music import AddMusicResult, AddMusicWorker
from album_builder.services.album_store import (
    AlbumStore,
    ReportsCleanupFailed,
)
from album_builder.services.alignment_service import (
    AlignmentService,
    whisperx_models_cached,
)
from album_builder.services.alignment_status import AlignmentStatus, compute_status
from album_builder.services.copy_songs import CopyResult, CopySongsWorker
from album_builder.services.duplicates import DuplicateReport, DuplicateWorker
from album_builder.services.export import ExportFailed, sanitise_title
from album_builder.services.library_watcher import LibraryWatcher
from album_builder.services.lyrics_tracker import LyricsTracker
from album_builder.services.mpris import MprisService
from album_builder.services.play_history import PlayHistory
from album_builder.services.playback_controller import PlaybackController
from album_builder.services.player import Player, PlayerState
from album_builder.services.playlist_files import (
    PLAYLIST_SUFFIXES,
    PlaylistFileError,
    read_playlist_file,
    write_playlist_file,
)
from album_builder.services.playlist_store import PlaylistStore
from album_builder.services.release_check import release_notes
from album_builder.services.replaygain import ReplayGainService
from album_builder.services.report import list_warnings, report_paths_for
from album_builder.services.smart_playlist_store import SmartPlaylistStore
from album_builder.services.updater import install_kind
from album_builder.services.usage_index import UsageIndex
from album_builder.services.window_placement import Placement, placement_for
from album_builder.ui.album_order_pane import AlbumOrderPane
from album_builder.ui.duplicates_dialog import DuplicatesDialog
from album_builder.ui.library_pane import LibraryPane
from album_builder.ui.lyric_timing_dialog import LyricTimingDialog
from album_builder.ui.mini_player import SWAP_SHORTCUT, MiniPlayer
from album_builder.ui.now_playing_pane import NowPlayingPane
from album_builder.ui.player_pane import PlayerPane
from album_builder.ui.playlists_pane import PlaylistsPane
from album_builder.ui.queue_pane import QueuePane
from album_builder.ui.smart_playlist_dialog import SmartPlaylistDialog
from album_builder.ui.theme import THEMES, Glyphs, palette_for, qt_stylesheet
from album_builder.ui.toast import Toast
from album_builder.ui.top_bar import TopBar
from album_builder.ui.tray import TrayIcon
from album_builder.ui.update_dialog import UpdateController
from album_builder.ui.window_util import bring_to_front, fit_to_screen
from album_builder.version import __version__

logger = logging.getLogger(__name__)

# Spec 10 §state.json: splitter_sizes is normalised to small relative ratios
# rather than DPI-dependent absolute pixels. The total only needs to be a
# stable small integer for round-trip identity; matches the spec example
# `[5, 3, 5]` (sum 13) but is otherwise arbitrary.
SPLITTER_RATIO_TOTAL = 13

# Spec 26 §4.4: while playing, state.json is saved this often, so a crash loses
# at most this much of the listening position. Read at each timer start.
POSITION_SAVE_INTERVAL_MS = 10_000
STARTUP_NOTES_MS = 20_000  # time to read several sentences

# A full window smaller than this is a mistake, never the user's size.
MIN_WINDOW_WIDTH = 400
MIN_WINDOW_HEIGHT = 300
# How often the app takes its size back from another program per show: enough
# to outlast a window script that reapplies its own, without fighting forever.
MAX_UNSQUASH = 10


def _redact_home(value: object) -> str:
    """Replace `$HOME` occurrences in `str(value)` with a literal `~`.

    The closeEvent failure summary lands on stderr (which a desktop launcher
    may redirect to a shared journal). Exception messages from os-level
    APIs commonly embed the absolute path that failed, which on a single-
    user machine reveals the username. Redacting `$HOME` -> `~` keeps the
    diagnostic intact (you can still tell *which* file failed) without
    leaking the home directory path. (L8-privacy.)"""
    s = str(value)
    home = str(Path.home())
    return s.replace(home, "~") if home else s


def _hamilton_ratios(pixels: list[int], total: int) -> list[int]:
    """Apportion `total` across the entries in `pixels` proportional to
    their values, preserving the sum (Hamilton's largest-remainder method).

    L8-M1: the previous `round(p * total / sum(pixels))` could produce
    `[1, 1, 1500] -> [1, 1, 13]` (sum 15) on pathological splits. Hamilton
    floors each share, then bumps the entries with the largest fractional
    remainders until the floors sum to `total`. Returns `[total, 0, ...]`
    style assignments only when the input degenerates to all-zero pixels.
    Each entry is at least 0 (Spec 10 §state.json: splitter_sizes >= 0)."""
    n = len(pixels)
    if n == 0:
        return []
    sum_p = sum(pixels)
    if sum_p <= 0:
        # Degenerate (no widget has been laid out yet). Spread evenly with
        # any rounding remainder allocated to the first entry.
        base = total // n
        remainder = total - base * n
        return [base + (remainder if i == 0 else 0) for i in range(n)]
    raw = [(p * total) / sum_p for p in pixels]
    floors = [int(r) for r in raw]
    deficit = total - sum(floors)
    # Allocate the deficit to the entries with the largest fractional parts.
    fractions = sorted(
        ((raw[i] - floors[i], i) for i in range(n)),
        key=lambda t: (-t[0], t[1]),
    )
    for k in range(deficit):
        _, i = fractions[k]
        floors[i] += 1
    return floors


def _find_song(library: Library, path: Path) -> Track | None:
    """`Library.find` for a path from someone else's file, which may be one the
    computer cannot follow (Python 3.11 and 3.12 raise RuntimeError on a loop)."""
    try:
        return library.find(path)
    except (OSError, RuntimeError, ValueError):
        return None


def _first_lines(entries: list[str]) -> list[str]:
    """The first 10 entries, one short line each, for a message box that must fit
    the screen."""
    flat = (" ".join(entry[:1000].split()) for entry in entries[:10])
    lines = [f"  {line[:120]}..." if len(line) > 120 else f"  {line}" for line in flat]
    if len(entries) > 10:
        lines.append("  " + tr("...and {count} more", count=len(entries) - 10))
    return lines


class MainWindow(QMainWindow):
    # Spec 30 §4.4: a blocking read_position answers from a worker thread.
    _mini_spot_read = pyqtSignal(object)

    def __init__(
        self,
        store: AlbumStore,
        library_watcher: LibraryWatcher,
        state: AppState,
        project_root: Path,
        *,
        placement: Placement | None = None,
    ):
        super().__init__()
        # Spec 26 INV-15: the last two normal (not maximised) geometries; see
        # _note_normal_geometry.
        self._normal_geometry: QRect | None = None
        self._prev_normal_geometry: QRect | None = None
        self._unsquash_count = 0
        self._store = store
        self._library_watcher = library_watcher
        self._state = state
        self._project_root = project_root
        # Title bar shows app + version so users can confirm at a glance
        # which build they're running (matters when the install at
        # ~/.local/share/album-builder/ drifts behind the dev tree).
        self.setWindowTitle(f"Album Builder v{__version__}")
        # Clamp restored geometry against pathological values (hand-edited
        # state.json with width=10 would open a 10 px wide window). Spec 10
        # documents minimum 100px implicit; explicit here so a corrupt cache
        # doesn't make the app unusable.
        # Then keep it on the screen: a size saved on a bigger monitor would
        # otherwise push the menu and tabs off the edge (MUSI-0381).
        width, height = (
            max(MIN_WINDOW_WIDTH, state.window.width),
            max(MIN_WINDOW_HEIGHT, state.window.height),
        )
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            self.setGeometry(fit_to_screen(
                width, height, state.window.x, state.window.y, screen.availableGeometry(),
            ))
        else:
            self.resize(width, height)
            self.move(max(0, state.window.x), max(0, state.window.y))
        # Spec 19: the stylesheet is applied by _apply_theme at the end of
        # __init__ (once the menu + palette-caching widgets exist), from the
        # persisted ui.theme, rather than a hardcoded dark-colourful here.

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(10)

        # TopBar is constructed here but added to the first tab below (Spec 15
        # two-tab restructure), not directly to `outer`.
        self.top_bar = TopBar(store)

        # Player + audio settings (Spec 06).
        self._player = Player(self)
        audio = read_audio()
        self._player.set_volume(audio.volume)
        self._player.set_muted(audio.muted)
        self._player.error.connect(self._on_player_error)

        # Library-wide playback orchestrator (Spec 15). Single owner of every
        # set_source / play / stop in response to queue navigation; preview and
        # the context-menu actions all route through it so there is no second
        # playback path fighting auto-advance.
        self._controller = PlaybackController(self._player, self)

        # Saved playlists (Spec 17, Phase D). Owns playlists.json; a corrupt
        # file degrades to an empty catalogue with load_failed set (toasted
        # once self._toast exists, below). Needs no library at construction.
        self._playlist_store = PlaylistStore(project_root, parent=self)
        # Spec 29: hearts and play counts, in play_history.json beside it. It
        # counts a play from the Player's own signals, in either tab.
        self._play_history = PlayHistory(
            project_root, self._player, library_watcher, parent=self,
        )
        # Spec 31: smart playlists, in smart_playlists.json. Songs come from
        # the library and the play history, so it is built after both.
        self._smart_store = SmartPlaylistStore(
            project_root, library_watcher, self._play_history, parent=self,
        )

        # UI-tier settings cached at startup (Spec 09 §The approve flow
        # step 6 + Spec 10 §`settings.json` schema). Re-reading on every
        # approve would add disk I/O to a hot path; if the user changes
        # the setting at runtime, the next app launch picks it up.
        self._ui_settings = read_ui()

        # Lyrics tracker + alignment service (Spec 07). The tracker
        # subscribes to player.position_changed and pushes the current
        # line index to the LyricsPanel via the wiring below; the service
        # owns the QThread workers that produce .lrc files on demand.
        self._tracker = LyricsTracker(self._player, self)
        self._alignment = AlignmentService(parent=self)
        self._alignment.status_changed.connect(self._on_alignment_status)
        self._alignment.progress.connect(self._on_alignment_progress)
        self._alignment.lyrics_ready.connect(self._on_lyrics_ready)
        self._alignment.error.connect(self._on_alignment_error)
        self._alignment.runtime_missing.connect(self._on_whisperx_missing)
        # Surface a single helpful dialog the first time WhisperX is
        # missing — same shape as the codec-class dialog for Spec 06.
        self._whisperx_dialog_shown = False

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        # Spec 13 §Layer placement: UsageIndex constructed after AlbumStore
        # has loaded (its __init__ called rescan() synchronously, so _albums
        # is populated). Parented to MainWindow so its lifetime is bounded;
        # Qt deletes the index before the model that holds the reference.
        self._usage_index = UsageIndex(self._store, parent=self)
        self._usage_index.rebuild()                   # initial seed
        self.library_pane = LibraryPane()
        self.library_pane.set_usage_index(self._usage_index)
        self.library_pane.set_library(library_watcher.library())
        self.album_order_pane = AlbumOrderPane()
        self.now_playing_pane = NowPlayingPane(self._player, self._controller)
        self.splitter.addWidget(self.library_pane)
        self.splitter.addWidget(self.album_order_pane)
        self.splitter.addWidget(self.now_playing_pane)
        # L8-H1: Qt renormalises setSizes() against the splitter's *current*
        # actual width. At construction the splitter has no real width yet
        # (it's near zero / sizeHint-driven), so the saved ratios drift on
        # first paint. Stash the desired sizes and apply them in showEvent
        # once the splitter has its real width.
        self._restore_splitter_sizes: list[int] = list(state.window.splitter_sizes)

        # Spec 15 two-tab restructure: curation (TopBar + splitter) is tab 1
        # "Album Builder"; the Up Next list is tab 2 "Player". The QTabWidget
        # is the central widget's main content; the Toast overlay and the
        # debounced state-save timer are unchanged.
        self.tabs = QTabWidget()
        curation = QWidget()
        curation_layout = QVBoxLayout(curation)
        curation_layout.setContentsMargins(0, 0, 0, 0)
        curation_layout.setSpacing(10)
        curation_layout.addWidget(self.top_bar)
        curation_layout.addWidget(self.splitter, stretch=1)
        self.tabs.addTab(curation, "Album Builder")
        # Spec 18 (Phase E): the Player tab is a dedicated listening surface.
        # PlayerPane composes the now-playing card + full transport (left) with
        # synced lyrics over an Up Next / Playlists tab group (right). It reuses
        # the same playlists_pane / queue_pane instances (reparented into it), so
        # all their MainWindow wiring below stays valid.
        self.playlists_pane = PlaylistsPane()
        self.queue_pane = QueuePane()
        # Spec 18 MP-2: the Player tab's own library, a second view over the
        # same LibraryWatcher (INV-18-2). Signals and playback/theme pushes are
        # wired for both panes together via _library_panes below.
        self.player_library_pane = LibraryPane(player_mode=True)
        self.player_library_pane.set_library(library_watcher.library())
        self._library_panes = (self.library_pane, self.player_library_pane)
        self._player_pane = PlayerPane(
            self._player, self._controller, self.queue_pane, self.playlists_pane,
            self.player_library_pane,
        )
        self.tabs.addTab(self._player_pane, tr("Player"))
        outer.addWidget(self.tabs, stretch=1)
        # Spec 26: state.json names the last tab, never its index, so a
        # reordering cannot open the wrong one.
        self._tab_by_name = dict(
            zip(TAB_NAMES, (curation, self._player_pane), strict=True)
        )

        # Spec 18 now-playing surfaces: the curation pane and the Player pane
        # both render the current track + lyrics. MainWindow fans updates to
        # every surface in one list, so a new surface is added here, not threaded
        # through each slot. Each surface exposes set_track(Track | None) and a
        # lyrics_panel; set_track(None) self-clears its own lyrics (symmetric).
        self._surfaces = (self.now_playing_pane, self._player_pane)
        self._lyrics_panels = tuple(s.lyrics_panel for s in self._surfaces)

        # Toast overlays the bottom of the central widget. Position is
        # updated on resize so it always sits above the bottom edge.
        self._toast = Toast(self)

        # MUSI-0371: songs dropped on the window are copied into the music folder.
        self.setAcceptDrops(True)
        self._add_music_worker: AddMusicWorker | None = None
        self._duplicate_worker: DuplicateWorker | None = None
        self._copy_worker: CopySongsWorker | None = None
        self._shut_down = False  # closeEvent has run
        QApplication.instance().aboutToQuit.connect(self._on_about_to_quit)
        self._copy_progress: QProgressDialog | None = None
        self._duplicates_dialog: DuplicatesDialog | None = None

        # Told in one toast when this window first shows (TC-10-31): before that
        # it would run out unseen.
        # Spec 17 §Startup degradation: a corrupt playlists.json started an
        # empty catalogue without touching the file (it is renamed to
        # .corrupt.bak on the first save).
        self._startup_notes: list[str] = []
        if store.not_opened:
            self._startup_notes.append(tr(
                "These album folders were not opened, because they are damaged or a "
                "copy of another album: {names}. Their files are still there.",
                names=", ".join(store.not_opened),
            ))
        if self._playlist_store.load_failed:
            self._startup_notes.append(tr(
                "playlists.json was unreadable; started an empty list. "
                "Your original file is preserved as playlists.json.corrupt.bak."
            ))
        elif self._playlist_store.read_only:
            self._startup_notes.append(tr(
                "Playlists were saved by a newer Album Builder. "
                "They are not shown, and changes will not be saved until you update the app."
            ))
        # Spec 29 §4.1: the same for play_history.json, and a newer app's file.
        if self._play_history.load_failed:
            self._startup_notes.append(tr(
                "play_history.json was unreadable; started with no hearts or play "
                "counts. Your original file is preserved as play_history.json.corrupt.bak."
            ))
        elif self._play_history.read_only:
            self._startup_notes.append(tr(
                "Hearts and play counts were saved by a newer Album Builder. "
                "Changes will not be saved until you update the app."
            ))
        # Spec 31 §4.3: the same for smart_playlists.json.
        if self._smart_store.load_failed:
            self._startup_notes.append(tr(
                "smart_playlists.json was unreadable; started with no smart playlists. "
                "Your original file is preserved as smart_playlists.json.corrupt.bak."
            ))
        elif self._smart_store.read_only:
            self._startup_notes.append(tr(
                "Smart playlists were saved by a newer Album Builder. "
                "They are not shown, and changes will not be saved until you update the app."
            ))

        # Debounced state-save timer for splitter / geometry mutations (TC-03-10).
        self._state_save_timer = QTimer(self)
        self._state_save_timer.setSingleShot(True)
        self._state_save_timer.setInterval(250)
        self._state_save_timer.timeout.connect(self._try_save_state)
        self._state_save_failed = False  # said so already; a song saves every 10 s

        # Spec 04 §Undo the last removal: (album id, song path, old position)
        # of the most recent removal, in memory only. The menu action is built
        # later, in _build_menu_bar.
        self._last_removal: tuple[UUID, Path, int] | None = None
        self._undo_remove_action: QAction | None = None

        # Wire signals
        self.top_bar.switcher.current_album_changed.connect(self._on_current_changed)
        store.album_removed.connect(self._on_album_removed_for_undo)
        store.save_failed.connect(self._on_save_failed)
        self.top_bar.rename_committed.connect(self._on_rename)
        self.top_bar.target_committed.connect(self._on_target)
        self.top_bar.approve_requested.connect(self._on_approve)
        self.top_bar.reopen_requested.connect(self._on_reopen)
        self.top_bar.switcher.new_album_requested.connect(self._on_new_album)
        self.top_bar.switcher.delete_requested.connect(self._on_delete_album)
        self.library_pane.selection_toggled.connect(self._on_selection_toggled)
        for pane in self._library_panes:
            pane.preview_play_requested.connect(self._on_preview_play)
        self.album_order_pane.reordered.connect(self._on_reorder_done)
        self.album_order_pane.preview_play_requested.connect(self._on_preview_play)
        # Spec 06 TC-06-20..22: row-body click on either pane previews the
        # row's metadata into now-playing without starting playback, but
        # only when the player is STOPPED.
        self.library_pane.row_body_clicked.connect(self._on_row_body_clicked)
        self.album_order_pane.row_body_clicked.connect(self._on_row_body_clicked)
        # Spec 15: library context-menu actions -> controller commands. The
        # play-all/from-here adapter passes start_index as the controller's
        # keyword-only arg (the signal carries it positionally).
        for pane in self._library_panes:
            pane.play_tracks_requested.connect(
                lambda tracks, start: self._controller.play_tracks(tracks, start_index=start)
            )
            pane.enqueue_requested.connect(self._controller.enqueue)
            pane.play_next_requested.connect(self._controller.play_next)
        # Controller -> UI: queue_changed rebuilds the Up Next list (and pulls
        # the highlight); current_changed updates the now-playing pane, re-syncs
        # lyrics, and writes last-played. row_activated jumps to a deck slot.
        self._controller.queue_changed.connect(self._on_queue_changed)
        self._controller.current_changed.connect(self._on_player_current_changed)
        self.queue_pane.row_activated.connect(self._controller.jump_to_position)
        for pane in self._library_panes:
            library_watcher.tracks_changed.connect(pane.set_library)
        library_watcher.tracks_changed.connect(self.album_order_pane.set_library)
        # TC-01-10: an unreadable song stops a rescan; say so, naming it.
        library_watcher.scan_failed.connect(self._on_library_scan_failed)
        if library_watcher.last_error:
            self._startup_notes.append(self._scan_failed_text(library_watcher.last_error))
        # Spec 17 (Phase D): saved playlists. The store drives both panes; both
        # are seeded once at construction (and the library once, so tracks
        # render with titles before the first rescan). tracks_changed also
        # re-resolves "(missing)" markers as the library changes.
        self._playlist_store.changed.connect(self.playlists_pane.set_playlists)
        self._playlist_store.save_failed.connect(self._on_save_failed)
        self.playlists_pane.set_playlists(self._playlist_store.playlists())
        for pane in self._library_panes:
            self._playlist_store.changed.connect(pane.set_playlists)
            pane.set_playlists(self._playlist_store.playlists())
        self.playlists_pane.set_library(library_watcher.library())
        library_watcher.tracks_changed.connect(self.playlists_pane.set_library)
        self.playlists_pane.create_requested.connect(self._on_new_playlist)
        self.playlists_pane.rename_committed.connect(self._on_rename_playlist)
        self.playlists_pane.delete_requested.connect(self._on_delete_playlist)
        self.playlists_pane.move_track_requested.connect(self._playlist_store.move_track)
        self.playlists_pane.remove_track_requested.connect(self._playlist_store.remove_track)
        self.playlists_pane.play_requested.connect(self._on_play_playlist)
        # Spec 29: the Player tab's hearts, play counts and built-in lists.
        self.player_library_pane.set_play_history(self._play_history)
        self._player_pane.set_play_history(self._play_history)
        self.playlists_pane.set_play_history(self._play_history)
        self.player_library_pane.favourite_toggled.connect(self._play_history.set_favourite)
        self._player_pane.favourite_toggled.connect(self._play_history.set_favourite)
        self.playlists_pane.smart_play_requested.connect(self._on_play_smart_list)
        # Spec 31: smart playlists in the same list; their own signals.
        self.playlists_pane.set_smart_store(self._smart_store)
        self._smart_store.save_failed.connect(self._on_save_failed)
        self.playlists_pane.create_smart_requested.connect(self._on_new_smart_playlist)
        self.playlists_pane.edit_smart_requested.connect(self._on_edit_smart_playlist)
        self.playlists_pane.rename_smart_committed.connect(self._on_rename_smart_playlist)
        self.playlists_pane.delete_smart_requested.connect(self._on_delete_smart_playlist)
        for pane in self._library_panes:
            pane.add_to_playlist_requested.connect(self._on_add_to_playlist)
            pane.choose_folder_requested.connect(self._on_choose_music_folder)
        # Lyrics: tracker → each panel (current-line index); each panel → service
        # (Align-now). Spec 18 fans both to every now-playing surface's panel;
        # the align handler acts on the loaded track, not the sending panel.
        for _panel in self._lyrics_panels:
            self._tracker.current_line_changed.connect(_panel.set_current_line)
            _panel.align_now_requested.connect(self._on_align_now_clicked)
            _panel.edit_timing_requested.connect(self._on_edit_timing_clicked)
        # Spec 06 TC-06-19: per-row PLAY/PAUSE glyph mirrors player state.
        # The two panes are agnostic of the Player; main_window pushes the
        # (active-path, playing) tuple on every state_changed.
        self._player.state_changed.connect(self._on_player_state_changed_for_rows)
        self._previewing = False  # the cards show a clicked row, not the loaded song
        # The song whose lyrics the panels show; a clicked row counts.
        self._lyrics_path: Path | None = None
        self._player.state_changed.connect(self._show_playing_track)
        self.splitter.splitterMoved.connect(lambda *_: self._state_save_timer.start())

        # Spec 20 (Phase G): MPRIS2 D-Bus service + system-tray control surface.
        # Both drive the same Player / PlaybackController as the in-app transports
        # (no second pipeline) and self-guard on desktop capability - no session
        # bus or no system tray degrades to a silent no-op. Parented to self so
        # they live and die with MainWindow.
        self._mpris = MprisService(
            self._player, self._controller, self._raise_active, parent=self
        )
        self._tray = TrayIcon(
            self._player, self._controller, self, self.windowIcon(), parent=self,
            surface=self.active_surface,
        )
        self._build_mini_player(placement)

        # Spec 21 (Phase F): ReplayGain volume normalization. Built before the
        # session restore below (whose current_changed levels the restored song)
        # and before the menu build (which reads its state). Parented to self. Persistence lives
        # in the menu handlers (guarded), not the service - mirroring _apply_theme.
        self._replaygain_settings = read_replaygain()
        self._replaygain = ReplayGainService(
            self._player, self._controller, self._replaygain_settings, parent=self
        )

        # Spec 00 keyboard shortcuts (closes indie-review Theme E).
        self._wire_shortcuts()

        # Spec 26 §4.3: restore the listening session, paused. It goes through
        # the controller, so current_changed drives the now-playing cards,
        # lyrics and ReplayGain exactly as auto-advance does.
        # No songs is most often a music drive that is not plugged in. Keep the
        # saved queue, also after it is plugged in, until something new is played.
        self._keep_saved_session = bool(
            state.playback.entries and not library_watcher.library().tracks
        )
        self._restore_session(state)
        self._wire_session_saves()
        self.tabs.setCurrentWidget(self._tab_by_name[state.last_tab])
        # Spec 26: the launch geometry is the normal one to save if the window
        # starts maximised and is never un-maximised.
        self._note_normal_geometry()
        if state.window.maximized:
            self.setWindowState(self.windowState() | Qt.WindowState.WindowMaximized)

        # Spec 06 TC-06-26: at construction time the player is already in
        # whatever state set_source left it (STOPPED on a fresh app start).
        # state_changed will not fire on its own — push the current state
        # through the row-state handler so the panes' cursor and glyph
        # caches start coherent. The handler writes (path, playing) into
        # the model; the cursor flips to PointingHandCursor for STOPPED.
        self._on_player_state_changed_for_rows(self._player.state())

        # Restore current album from state (TC-03-07) with fallback (TC-03-09)
        if state.current_album_id and store.get(state.current_album_id):
            self.top_bar.switcher.set_current(state.current_album_id)
        else:
            albums = store.list()
            if albums:
                self.top_bar.switcher.set_current(albums[0].id)

        # Spec 19: build the menu bar (File / View -> Theme / Help), then apply
        # the persisted theme through the same path a live switch uses (the two
        # palette-caching widgets and the menu radio now exist).
        self._current_theme = "dark-colourful"
        # Spec 28: self-update; inert (no menu entries, no requests) unless
        # this copy runs from an AppImage.
        self._updates = UpdateController(self, install_kind())
        self._build_menu_bar()
        self._apply_theme(self._ui_settings.theme, persist=False)

    # ---- Theme (Spec 19) --------------------------------------------

    def _build_menu_bar(self) -> None:
        bar = self.menuBar()

        file_menu = bar.addMenu(tr("File"))
        # Menu items wrap the EXISTING handlers/shortcuts (Ctrl+N / Ctrl+Q are
        # still bound in _wire_shortcuts); no accelerator is set here to avoid a
        # second, ambiguous binding for the same key. Late-bound lambdas so the
        # handler is looked up on self at trigger time (overridable, testable).
        file_menu.addAction(tr("New Album"), lambda: self._on_new_album())
        file_menu.addAction(
            tr("Restore Deleted Album..."), lambda: self._on_restore_album(),
        )
        file_menu.addAction(
            tr("Choose Music Folder..."), lambda: self._on_choose_music_folder(),
        )
        file_menu.addAction(tr("Add Music..."), lambda: self._on_add_music())
        file_menu.addAction(
            tr("Find Duplicates..."), lambda: self._on_find_duplicates(),
        )
        file_menu.addSeparator()
        file_menu.addAction(
            tr("Import Playlist..."), lambda: self._on_import_playlist(),
        )
        file_menu.addAction(
            tr("Export Playlist..."), lambda: self._on_export_playlist(),
        )
        file_menu.addSeparator()
        file_menu.addAction(
            tr("Copy Album to a Folder..."), lambda: self._on_copy_album(),
        )
        file_menu.addAction(
            tr("Copy Playlist to a Folder..."), lambda: self._on_copy_playlist(),
        )
        file_menu.addSeparator()
        file_menu.addAction(tr("Quit"), lambda: self.close())

        edit_menu = bar.addMenu(tr("Edit"))
        # Ctrl+Z is bound in _wire_shortcuts (suppressed in text fields), so
        # this item carries no accelerator, as for the File items above.
        self._undo_remove_action = edit_menu.addAction(
            tr("Undo Remove Song"), lambda: self._on_undo_remove(),
        )
        self._refresh_undo_remove()

        view_menu = bar.addMenu(tr("View"))
        theme_menu = view_menu.addMenu(tr("Theme"))
        self._theme_group = QActionGroup(self)
        self._theme_group.setExclusive(True)
        self._theme_actions: dict[str, object] = {}
        for theme_id, (display_name, _factory) in THEMES.items():
            act = theme_menu.addAction(tr(display_name))
            act.setCheckable(True)
            self._theme_group.addAction(act)
            # `triggered` fires on user activation only (not on programmatic
            # setChecked), so the check in _apply_theme cannot re-enter here.
            act.triggered.connect(
                lambda _checked=False, tid=theme_id: self._apply_theme(
                    tid, persist=True
                )
            )
            self._theme_actions[theme_id] = act

        # Spec 25: View -> Language, after Theme. Native names come from the
        # catalogs; the choice is saved and applies on the next start.
        language_menu = view_menu.addMenu(tr("Language"))
        language_group = QActionGroup(self)
        language_group.setExclusive(True)
        stored = read_ui().language
        for code, label in (
            ("system", tr("System default")),
            *((c, i18n.language_name(c)) for c in i18n.SUPPORTED),
        ):
            act = language_menu.addAction(label)
            act.setCheckable(True)
            act.setChecked(code == stored)
            language_group.addAction(act)
            act.triggered.connect(
                lambda _checked=False, c=code, name=label: self._on_language_chosen(c, name)
            )

        # Spec 30: View -> Mini player.
        view_menu.addSeparator()
        self._mini_action = view_menu.addAction(tr("Mini player"))
        self._mini_action.setShortcut(QKeySequence(SWAP_SHORTCUT))
        self._mini_action.triggered.connect(self.enter_mini)

        # Spec 21: Playback -> Volume Levelling, after View and before Help.
        playback_menu = bar.addMenu(tr("Playback"))
        # Spec 15 TC-15-37: the controller clears the tick once it has stopped.
        self._stop_after_action = playback_menu.addAction(tr("Stop after this song"))
        self._stop_after_action.setCheckable(True)
        self._stop_after_action.triggered.connect(self._controller.set_stop_after_current)
        self._controller.stop_after_current_changed.connect(self._stop_after_action.setChecked)
        playback_menu.addSeparator()
        self._rg_toggle_action = playback_menu.addAction(
            tr("Volume Levelling (ReplayGain)")
        )
        self._rg_toggle_action.setCheckable(True)
        self._rg_toggle_action.setChecked(self._replaygain.enabled())
        self._rg_toggle_action.triggered.connect(
            lambda checked: self._on_replaygain_toggled(checked)
        )
        ref_menu = playback_menu.addMenu(tr("Levelling reference"))
        self._rg_mode_group = QActionGroup(self)
        self._rg_mode_group.setExclusive(True)
        for mode_id, display_name in (("album", tr("Album")), ("track", tr("Track"))):
            act = ref_menu.addAction(display_name)
            act.setCheckable(True)
            act.setChecked(self._replaygain.mode() == mode_id)
            self._rg_mode_group.addAction(act)
            act.triggered.connect(
                lambda _checked=False, mid=mode_id: self._on_replaygain_mode(mid)
            )

        help_menu = bar.addMenu(tr("Help"))
        help_menu.addAction(tr("Keyboard shortcuts"), lambda: self._show_help())
        if self._updates.actions:
            help_menu.addSeparator()
            help_menu.addActions(self._updates.actions)

    def _apply_theme(self, theme_id: str, *, persist: bool) -> None:
        palette = palette_for(theme_id)
        self.setStyleSheet(qt_stylesheet(palette))
        # The mini player has no parent (Spec 30 §4.2), so it inherits nothing.
        self._mini.setStyleSheet(self.styleSheet())
        # Refresh the imperative-styled widgets (the rest follow the QSS swap).
        # Spec 18: both now-playing surfaces' lyrics panels, not just curation's.
        for panel in self._lyrics_panels:
            panel.set_palette(palette)
        for pane in self._library_panes:
            pane.set_palette(palette)
        self._current_theme = theme_id
        action = self._theme_actions.get(theme_id)
        if action is not None:
            action.setChecked(True)
        if persist:
            # Spec 25: carry the other ui fields (language) forward.
            new_settings = replace(read_ui(), theme=theme_id)
            try:
                write_ui(new_settings)
                self._ui_settings = new_settings
            except OSError as exc:
                # An uncaught exception in this triggered slot would qFatal the
                # app; a failed settings write must only cost persistence.
                self._show_toast(tr("Couldn't save theme choice: {error}", error=exc))

    # ---- ReplayGain (Spec 21) ---------------------------------------

    def _on_replaygain_toggled(self, checked: bool) -> None:
        # Runtime re-level via the service, then persist (guarded like
        # _apply_theme - an uncaught raise in this triggered slot would qFatal).
        self._replaygain.set_enabled(checked)
        self._persist_replaygain(enabled=checked, mode=self._replaygain.mode())

    def _on_replaygain_mode(self, mode: str) -> None:
        self._replaygain.set_mode(mode)
        self._persist_replaygain(enabled=self._replaygain.enabled(), mode=mode)

    def _persist_replaygain(self, *, enabled: bool, mode: str) -> None:
        new_settings = ReplayGainSettings(enabled=enabled, mode=mode)
        try:
            write_replaygain(new_settings)
            self._replaygain_settings = new_settings
        except OSError as exc:
            self._show_toast(tr("Couldn't save levelling choice: {error}", error=exc))

    def _current_album(self):
        cid = self.top_bar.switcher.current_id
        return self._store.get(cid) if cid else None

    def _on_current_changed(self, album_id) -> None:
        # Keep the store's current id in step with the switcher: delete()
        # relies on it to fall back to the first remaining album (TC-02-16).
        if album_id is None or self._store.get(album_id) is not None:
            self._store.set_current(album_id)
        self.top_bar.set_current(album_id)
        album = self._store.get(album_id) if album_id else None
        self.library_pane.set_current_album(album)
        self.album_order_pane.set_album(
            album, list(self._library_watcher.library().tracks) if album else []
        )
        self._state.current_album_id = album_id
        self._state_save_timer.start()
        self._refresh_undo_remove()

    def _on_rename(self, album_id: UUID, new_name: str) -> None:
        album = self._store.get(album_id)
        old_name = album.name if album is not None else None
        try:
            self._store.rename(album_id, new_name)
            if album is not None and album.name != old_name:
                # The playlist and CUE sheet carry the album's name (Spec 08).
                self._store.schedule_export(album_id, self._library_watcher.library())
        # Neither error may escape this slot: PyQt aborts the app on an
        # uncaught exception.
        except ValueError:
            QMessageBox.warning(self, tr("Cannot rename album"), tr(
                "An album name must be 1 to 80 characters on one line, and "
                "must not end in a date such as \" - 2026-11-05\"."
            ))
        except OSError as exc:
            QMessageBox.warning(self, tr("Cannot rename album"), tr(
                "Couldn't rename the album folder: {error}", error=exc
            ))
        self.top_bar.set_current(album_id)  # shows the name now in force

    def _on_target(self, album_id: UUID, n: int) -> None:
        album = self._store.get(album_id)
        if album is None or n == album.target_count:
            return  # unchanged on focus-out: nothing to save or export
        try:
            album.set_target(n)
        except ValueError as exc:
            QMessageBox.warning(self, tr("Cannot lower target"), str(exc))
            self.top_bar.set_current(album_id)  # revert UI
            return
        self._store.schedule_save(album_id)
        self._store.schedule_export(album_id, self._library_watcher.library())
        self.top_bar.set_current(album_id)

    def _on_approve(self, album_id: UUID) -> None:
        album = self._store.get(album_id)
        if album is None:
            return
        # Pre-flight summary (Spec 09 §The approve flow step 2).
        warnings = list(list_warnings(album, self._library_watcher.library()))
        warn_text = "\n".join(f"  - {w}" for w in warnings) if warnings else ""
        body = tr(
            "Approve '{name}'?\n\n"
            "This will export symlinks + a printable PDF + HTML report, "
            "then lock the album from edits until you reopen it.\n\n"
            "{selected} of {target} tracks selected.",
            name=album.name, selected=len(album.track_paths), target=album.target_count,
        )
        if warn_text:
            body += "\n\n" + tr("Warnings:\n{warnings}", warnings=warn_text)
        notes = release_notes(album, self._library_watcher.library())
        if notes:
            body += "\n\n" + tr(
                "Only if you plan to sell this album:\n{notes}",
                notes="\n".join(f"  - {n}" for n in notes))
        # Custom dialog: Spec 09 §The approve flow step 3 mandates literal
        # button labels ("Approve and generate report" / "Cancel") with
        # default-Cancel for destructive UI. Qt's `question()` shorthand
        # localises to "Yes/No" with default-Yes - wrong on both counts.
        msg = QMessageBox(self)
        msg.setWindowTitle(tr("Approve album"))
        msg.setText(body)
        msg.setIcon(QMessageBox.Icon.Question)
        approve_btn = msg.addButton(
            tr("Approve and generate report"), QMessageBox.ButtonRole.AcceptRole,
        )
        cancel_btn = msg.addButton(QMessageBox.StandardButton.Cancel)
        msg.setDefaultButton(cancel_btn)
        msg.exec()
        if msg.clickedButton() is not approve_btn:
            return
        # Disable the approve button for the duration so a re-entrant click
        # is dropped (Spec 09 §The approve flow step 3).
        self.top_bar.btn_approve.setEnabled(False)
        approve_failed = False
        try:
            try:
                self._store.approve(album_id, library=self._library_watcher.library())
            except (FileNotFoundError, ValueError, OSError, ExportFailed) as exc:
                approve_failed = True
                # Spec 09 §Errors: surface via toast + modal warning.
                self._show_toast(tr("Approve failed: {error}", error=exc))
                QMessageBox.warning(self, tr("Cannot approve"), str(exc))
                return
            except Exception as exc:
                # Catch-all for unexpected exceptions: without this, PyQt6
                # escalates uncaught slot exceptions to qFatal and aborts
                # the process. logger.exception writes the full traceback
                # to stderr/journal; traceback.print_exc mirrors it to
                # stderr unconditionally so a terminal-launched run shows
                # it directly for copy-paste reporting.
                import traceback
                approve_failed = True
                logger.exception("approve failed: unexpected exception")
                traceback.print_exc()
                self._show_toast(tr("Approve failed: {error}", error=type(exc).__name__))
                QMessageBox.critical(
                    self, tr("Cannot approve"),
                    tr(
                        "Unexpected error during approve:\n\n"
                        "{error_type}: {error}\n\n"
                        "Full traceback printed to terminal/journal.",
                        error_type=type(exc).__name__, error=exc,
                    ),
                )
                return
        finally:
            # Re-enable on failure paths; success path hides the button via
            # TopBar.set_current below.
            self.top_bar.btn_approve.setEnabled(True)
        if approve_failed:
            return
        self._refresh_panes_after_lifecycle_change(album_id)
        # Success toast (Spec 09 §The approve flow step 5).
        try:
            folder = self._store.folder_for(album_id)
            _, pdf = report_paths_for(album, folder / "reports")
            self._show_toast(
                tr("Approved {icon} report at {path}", icon=Glyphs.MIDDOT, path=pdf)
            )
            # xdg-open the reports folder (Spec 09 §The approve flow step 6).
            if self._ui_settings.open_report_folder_on_approve:
                self._open_in_file_manager(folder / "reports")
        except (OSError, AttributeError) as exc:
            logger.warning("post-approve niceties failed: %s", exc)

    def _on_reopen(self, album_id: UUID) -> None:
        album = self._store.get(album_id)
        if album is None:
            return
        folder = self._store.folder_for(album_id)
        html, pdf = report_paths_for(album, folder / "reports")
        confirm = tr(
            "Reopening will delete the approved report ({pdf} + {html}). "
            "The symlink folder and playlist are kept. Continue?",
            pdf=pdf.name, html=html.name,
        )
        msg = QMessageBox(self)
        msg.setWindowTitle(tr("Reopen for editing"))
        msg.setText(confirm)
        msg.setIcon(QMessageBox.Icon.Warning)
        continue_btn = msg.addButton(tr("Continue"), QMessageBox.ButtonRole.DestructiveRole)
        cancel_btn = msg.addButton(QMessageBox.StandardButton.Cancel)
        msg.setDefaultButton(cancel_btn)
        msg.exec()
        if msg.clickedButton() is not continue_btn:
            return
        try:
            self._store.unapprove(album_id)
        except ReportsCleanupFailed as exc:
            self._show_toast(tr("Reopen partial: {error}", error=exc))
            QMessageBox.warning(self, tr("Reopen failed"), str(exc))
            return
        except OSError as exc:
            QMessageBox.warning(self, tr("Reopen failed"), str(exc))
        self._refresh_panes_after_lifecycle_change(album_id)

    def _refresh_panes_after_lifecycle_change(self, album_id: UUID) -> None:
        """Rebuild the usage index, then refresh the three panes.

        Spec 13 `Behavior` rule: the rebuild MUST run before the pane-refresh
        chain so the Used column paints once with correct counts (not stale
        then fresh across two frames). Shared by `_on_approve` and `_on_reopen`
        - the only two album-lifecycle transitions that change usage counts.
        The rebuild is wrapped in try/except so a rebuild failure does not roll
        back the successful approve/reopen; the next album-lifecycle signal
        recovers (TC-13-08(b)).
        """
        try:
            self._usage_index.rebuild()
        except Exception:
            logger.exception("usage_index.rebuild after lifecycle change failed")
        self.top_bar.set_current(album_id)
        self.library_pane.set_current_album(self._store.get(album_id))
        self.album_order_pane.set_album(
            self._store.get(album_id), list(self._library_watcher.library().tracks)
        )

    def _on_choose_music_folder(self) -> None:
        """Spec 01: pick the folder the library scans, save it, rescan now."""
        current = self._library_watcher.library().folder
        chosen = QFileDialog.getExistingDirectory(
            self, tr("Choose music folder"), str(current),
        )
        if not chosen:
            return
        folder = Path(chosen)
        try:
            write_tracks_folder(folder)
        except OSError as exc:
            self._show_toast(tr("Couldn't save music folder: {error}", error=exc))
            return
        self._library_watcher.set_folder(folder)

    # ---- Add music (MUSI-0371) ---------------------------------------------

    def _on_add_music(self) -> None:
        """Pick songs to copy into the music folder."""
        patterns = " ".join(f"*{ext}" for ext in sorted(SUPPORTED_EXTENSIONS))
        chosen, _ = QFileDialog.getOpenFileNames(
            self, tr("Add Music..."), str(Path.home()), f"{tr('Songs')} ({patterns})",
        )
        if chosen:
            self._start_add_music([Path(p) for p in chosen])

    def dragEnterEvent(self, event) -> None:
        # No exception may leave a Qt event handler (as dropEvent below).
        try:
            if any(url.isLocalFile() for url in event.mimeData().urls()):
                event.acceptProposedAction()
                return
        except Exception:
            logger.exception("add music: drag-enter failed")
        event.ignore()

    def dropEvent(self, event) -> None:
        # No exception may leave a Qt event handler: on Windows it aborts.
        try:
            paths = [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()]
            if paths:
                event.acceptProposedAction()
                self._start_add_music(paths)
        except Exception:
            logger.exception("add music: drop failed")

    def _start_add_music(self, paths: list[Path]) -> None:
        if self._add_music_worker is not None:
            self._show_toast(tr("Still adding songs. Try again when it finishes."))
            return
        worker = AddMusicWorker(paths, self._library_watcher.library().folder, parent=self)
        worker.done.connect(self._on_add_music_done)
        worker.finished.connect(worker.deleteLater)
        self._add_music_worker = worker
        self._show_toast(tr("Adding songs..."))
        worker.start()

    def _on_add_music_done(self, result: AddMusicResult) -> None:
        self._add_music_worker = None
        try:
            self._library_watcher.refresh()
            self._report_add_music(result)
        except Exception:
            logger.exception("add music: showing the result failed")

    def _report_add_music(self, result: AddMusicResult) -> None:
        """A toast for a plain success; a message box that stays until closed
        when a song was saved under a new name or could not be copied."""
        lines = [tr("Songs added: {count}", count=len(result.added))]
        if result.renamed:
            lines += ["", tr(
                "These have the same name as a song you already have. "
                "Both are kept; the new copy was saved as:"
            )]
            lines += [f"  {new}" for _old, new in result.renamed]
        if result.failed:
            lines += ["", tr("These could not be copied:")]
            lines += [f"  {name}: {error}" for name, error in result.failed]
        if result.renamed or result.failed:
            QMessageBox.information(self, tr("Add Music..."), "\n".join(lines))
        elif result.added:
            self._show_toast(lines[0])
        else:
            self._show_toast(tr("No songs found to add."))

    # ---- Duplicate checker (MUSI-0386) -------------------------------------

    def _on_find_duplicates(self) -> None:
        """List songs held more than once; never removes one (discovery S7)."""
        if self._duplicate_worker is not None:
            self._show_toast(tr("Still looking for duplicates. Try again when it finishes."))
            return
        worker = DuplicateWorker(self._library_watcher.library().tracks, parent=self)
        worker.done.connect(self._on_duplicates_done)
        worker.finished.connect(worker.deleteLater)
        self._duplicate_worker = worker
        self._show_toast(tr("Looking for duplicate songs..."))
        worker.start()

    def _on_duplicates_done(self, report: DuplicateReport) -> None:
        self._duplicate_worker = None
        try:
            if report.error:
                QMessageBox.warning(
                    self, tr("Find Duplicates..."),
                    tr("The duplicate check failed: {error}", error=report.error),
                )
                return
            if not (report.exact or report.likely or report.unreadable):
                self._show_toast(tr("No duplicate songs found."))
                return
            library = self._library_watcher.library()
            if self._duplicates_dialog is not None:
                self._duplicates_dialog.close()
            self._duplicates_dialog = DuplicatesDialog(
                report, {t.path: t for t in library.tracks}, library.folder, parent=self,
            )
            self._duplicates_dialog.show()
        except Exception:
            logger.exception("duplicates: showing the result failed")

    def _on_language_chosen(self, code: str, name: str) -> None:
        """Spec 25: save the language; it takes effect on the next start."""
        current = read_ui()
        if current.language == code:
            return
        try:
            write_ui(replace(current, language=code))
        except OSError as exc:
            self._show_toast(tr("Couldn't save language choice: {error}", error=exc))
            return
        self._show_toast(tr("Restart Album Builder to use {language}.", language=name))

    def _on_library_scan_failed(self, error: str) -> None:
        self._show_toast(self._scan_failed_text(error))

    def _scan_failed_text(self, error: str) -> str:
        return tr("Couldn't read your music folder: {error}", error=error)

    def _show_toast(self, message: str) -> None:
        """Surface a message via the toast widget. The toast is constructed
        in `__init__` as `self._toast`, so the attribute is always present
        in normal init; the hasattr guard remains for test-isolation
        contexts that might bypass `__init__`."""
        toast = getattr(self, "_toast", None)
        if toast is not None and hasattr(toast, "show_message"):
            toast.show_message(message)
            self._place_toast()
        else:
            logger.info("toast: %s", message)

    def _open_in_file_manager(self, folder: Path) -> None:
        """Reveal the given folder in the OS file manager; best-effort (Spec 22).

        Cross-platform via QDesktopServices (xdg-open on Linux, ShellExecute on
        Windows, open on macOS). Failure never propagates (INV-22-4).
        """
        try:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):
                logger.warning("open folder failed: %s", folder)
        except Exception as exc:  # never let a UI-open failure escape (INV-22-4)
            logger.warning("open folder raised: %s", exc)

    def _on_new_album(self) -> None:
        name, ok = QInputDialog.getText(
            self, tr("New album"), tr("Album name (1-80 chars):"),
        )
        if not ok or not name.strip():
            return
        target, ok = QInputDialog.getInt(
            self, tr("Target track count"), tr("How many tracks?"), 12, 1, 99,
        )
        if not ok:
            return
        try:
            album = self._store.create(name=name.strip(), target_count=target)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, tr("Cannot create album"), str(exc))
            return
        self.top_bar.switcher.set_current(album.id)

    def _on_delete_album(self, album_id: UUID) -> None:
        album = self._store.get(album_id)
        if album is None:
            return
        if QMessageBox.question(
            self, tr("Delete album"),
            tr(
                "Delete '{name}'? You can bring it back later with "
                "File > Restore Deleted Album.",
                name=album.name,
            ),
        ) != QMessageBox.StandardButton.Yes:
            return
        try:
            self._store.delete(album_id)
        except OSError as exc:  # on Windows, a report still open in a viewer
            QMessageBox.warning(self, tr("Cannot delete album"), str(exc))
            return
        self.top_bar.switcher.set_current(self._store.current_album_id)

    def _on_restore_album(self) -> None:
        trashed = self._store.trashed()
        if not trashed:
            self._show_toast(tr("No deleted albums to restore."))
            return
        labels = [
            tr(
                "{name} (deleted {when})",
                name=t.name, when=f"{t.deleted_at.astimezone():%Y-%m-%d %H:%M}",
            )
            if t.deleted_at else t.name
            for t in trashed
        ]
        choice, ok = QInputDialog.getItem(
            self, tr("Restore deleted album"), tr("Album to restore:"), labels, 0, False,
        )
        if not ok or choice not in labels:
            return
        try:
            album = self._store.restore(trashed[labels.index(choice)].path)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, tr("Cannot restore album"), str(exc))
            return
        self.top_bar.switcher.set_current(album.id)
        self._show_toast(tr("Restored '{name}'.", name=album.name))

    # --- Saved playlists (Spec 17, Phase D) --------------------------------

    def _on_new_playlist(self) -> None:
        name, ok = QInputDialog.getText(
            self, tr("New playlist"), tr("Playlist name:"),
        )
        # A cancelled or strip-empty name creates nothing (so Playlist.create's
        # ValueError is never reached). Spec 17 §Create.
        if not ok or not name.strip():
            return
        self._playlist_store.create(name.strip())

    def _on_rename_playlist(self, playlist_id: str, new_name: str) -> None:
        try:
            self._playlist_store.rename(playlist_id, new_name)
        except ValueError:
            # Empty name: the store rejected it (no persist, no changed). Revert
            # the inline edit by re-rendering from the store (Spec 17 §Rename).
            self.playlists_pane.set_playlists(self._playlist_store.playlists())

    def _on_delete_playlist(self, playlist_id: str) -> None:
        pl = self._playlist_store.find(playlist_id)
        if pl is not None and self._confirm_delete_playlist(pl.name):
            self._playlist_store.delete(playlist_id)

    def _confirm_delete_playlist(self, name: str) -> bool:
        # Default-Cancel confirm: a deleted playlist keeps no backup (unlike an
        # album's .trash), so the safer default-Cancel form is used here rather
        # than the plainer question() Yes/No shorthand (Spec 17 §Delete).
        msg = QMessageBox(self)
        msg.setWindowTitle(tr("Delete playlist"))
        msg.setText(
            tr("Delete playlist '{name}'? This cannot be undone.", name=name)
        )
        msg.setIcon(QMessageBox.Icon.Question)
        delete_btn = msg.addButton(tr("Delete"), QMessageBox.ButtonRole.AcceptRole)
        cancel_btn = msg.addButton(QMessageBox.StandardButton.Cancel)
        msg.setDefaultButton(cancel_btn)
        msg.exec()
        return msg.clickedButton() is delete_btn

    def _playlist_file_filter(self) -> str:
        return f"{tr('Playlist files')} ({' '.join(f'*{s}' for s in PLAYLIST_SUFFIXES)})"

    def _on_import_playlist(self) -> None:
        """Make a saved playlist from another player's file (Spec 17)."""
        chosen, _ = QFileDialog.getOpenFileName(
            self, tr("Import Playlist..."), str(Path.home()), self._playlist_file_filter(),
        )
        if not chosen:
            return
        source = Path(chosen)
        try:
            read = read_playlist_file(source)
        except PlaylistFileError:
            QMessageBox.warning(self, tr("Import Playlist..."), tr(
                "{name} is not a playlist file this app can read "
                "(M3U, M3U8, XSPF or PLS).", name=source.name,
            ))
            return
        except OSError as exc:
            QMessageBox.warning(self, tr("Import Playlist..."), tr(
                "Couldn't open {name}: {error}", name=source.name, error=exc,
            ))
            return
        library = self._library_watcher.library()
        tracks = [_find_song(library, path) for path in read.songs]
        found = [track.path for track in tracks if track is not None]
        left_out = [
            str(path) for path, track in zip(read.songs, tracks, strict=True) if track is None
        ] + read.other
        if not found:
            QMessageBox.warning(self, tr("Import Playlist..."), tr(
                "None of its songs are in your library, so no playlist was made."
            ))
            return
        playlist = self._playlist_store.create(read.name, found)
        self.playlists_pane.select_playlist(playlist.id)
        added = tr("Songs added: {count}", count=len(found))
        if left_out:
            # The file's own text must not come first: Qt would read a tag there
            # as formatting.
            QMessageBox.information(self, tr("Import Playlist..."), "\n".join([
                added, "", tr("These are not songs in your library, so they were left out:"),
                *_first_lines(left_out),
            ]))
        else:
            self._show_toast(tr("Imported playlist '{name}'.", name=playlist.name) + " " + added)

    def _on_export_playlist(self) -> None:
        """Write the selected saved playlist as a file for another player."""
        playlist = self._playlist_store.find(self.playlists_pane.current_playlist_id() or "")
        if playlist is None:
            self._show_toast(tr("Select one of your own playlists first, then export it."))
            return
        file_name = (sanitise_title(playlist.name) or "playlist") + PLAYLIST_SUFFIXES[0]
        chosen, _ = QFileDialog.getSaveFileName(
            self, tr("Export Playlist..."), str(Path.home() / file_name),
            self._playlist_file_filter(),
        )
        if not chosen:
            return
        target = Path(chosen)
        if target.suffix.lower() not in PLAYLIST_SUFFIXES:
            # The dialog asked about replacing the name as typed, not this one.
            target = target.with_name(target.name + PLAYLIST_SUFFIXES[0])
            if os.path.exists(target) and QMessageBox.question(
                self, tr("Export Playlist..."),
                tr("{name} already exists. Replace it?", name=target.name),
            ) != QMessageBox.StandardButton.Yes:
                return
        library = self._library_watcher.library()
        songs = [(path, library.find(path)) for path in playlist.track_paths]
        try:
            left_out = write_playlist_file(target, playlist.name, songs)
        except OSError as exc:
            QMessageBox.warning(self, tr("Export Playlist..."), tr(
                "Couldn't save {name}: {error}", name=target.name, error=exc,
            ))
            return
        if left_out:
            QMessageBox.information(self, tr("Export Playlist..."), "\n".join([
                tr("This kind of file cannot hold these file names, so they were left out:"),
                *_first_lines([ascii(str(path)) for path in left_out]),
            ]))
        else:
            self._show_toast(tr("Saved {name}.", name=target.name))

    # --- Copy to a folder (Spec 08) -----------------------------------------

    def _on_copy_album(self) -> None:
        album = self._current_album()
        if album is None or not album.track_paths:
            self._show_toast(tr("This album has no songs to copy."))
            return
        self._start_copy(tr("Copy Album to a Folder..."), album.name, album.track_paths)

    def _on_copy_playlist(self) -> None:
        shown = self.playlists_pane.shown_songs()
        if shown is None or not shown[1]:
            self._show_toast(tr("Select a playlist that has songs first, then copy it."))
            return
        self._start_copy(tr("Copy Playlist to a Folder..."), *shown)

    def _start_copy(self, title: str, name: str, paths: Iterable[Path]) -> None:
        """Ask where, then copy the songs there (a USB stick, a phone folder)."""
        if self._copy_worker is not None:
            self._show_toast(tr("Still copying songs. Try again when it finishes."))
            return
        library = self._library_watcher.library()
        songs = [(path, library.find(path)) for path in paths]
        # Where Linux shows a plugged-in stick; elsewhere start at home.
        sticks = Path("/run/media") / Path.home().name
        start = sticks if os.path.isdir(sticks) else Path.home()
        chosen = QFileDialog.getExistingDirectory(self, title, str(start))
        if not chosen:
            return
        progress = QProgressDialog(
            tr("Copying songs..."), tr("Cancel"), 0, len(songs), self,
        )
        progress.setWindowTitle(title)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        # The last song ends the bar before the playlist file is written.
        progress.setAutoReset(False)
        worker = CopySongsWorker(name, songs, Path(chosen), parent=self)
        worker.progressed.connect(self._on_copy_progress)
        worker.done.connect(lambda result: self._on_copy_done(title, result))
        worker.finished.connect(worker.deleteLater)
        progress.canceled.connect(worker.requestInterruption)
        self._copy_worker, self._copy_progress = worker, progress
        progress.setValue(0)
        worker.start()

    def _on_copy_progress(self, done: int) -> None:
        # After Cancel a late count would bring the closed dialog back.
        if self._copy_progress is not None and not self._copy_progress.wasCanceled():
            self._copy_progress.setValue(done)

    def _on_copy_done(self, title: str, result: CopyResult) -> None:
        self._copy_worker = None
        if self._copy_progress is not None:
            self._copy_progress.reset()
            self._copy_progress.deleteLater()
            self._copy_progress = None
        try:
            self._report_copy(title, result)
        except Exception:
            logger.exception("copy songs: showing the result failed")

    def _report_copy(self, title: str, result: CopyResult) -> None:
        if result.leftover is not None:
            after = tr("Part of the copy is still in {folder}.", folder=result.leftover)
        else:
            after = tr("Nothing was left there.")
        if result.cancelled:
            self._show_toast(tr("Copying stopped.") + " " + after)
        elif result.no_room:
            QMessageBox.warning(self, title, tr(
                "There is not enough room there for these songs. Nothing was copied."
            ))
        elif result.error:
            QMessageBox.warning(self, title, "\n".join([
                tr("The songs could not be copied.") + " " + after, "", result.error,
            ]))
        else:
            copied = tr("Songs copied: {count}", count=result.copied)
            if not result.left_out:
                self._show_toast(copied + " " + tr("They are in {folder}.", folder=result.folder))
                return
            QMessageBox.warning(self, title, "\n".join([
                copied, "", tr("These could not be copied:"), *_first_lines(list(result.left_out)),
            ]))

    # --- Smart playlists (Spec 31) -----------------------------------------

    def _smart_dialog(self, existing: SmartPlaylist | None) -> SmartPlaylist | None:
        """Open the rule editor; the edited playlist, or None on Cancel."""
        dialog = SmartPlaylistDialog(
            existing, lambda pl: len(self._smart_store.songs_for(pl)), self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return dialog.result_playlist()

    def _on_new_smart_playlist(self) -> None:
        pl = self._smart_dialog(None)
        if pl is not None:
            self._smart_store.create(pl)

    def _on_edit_smart_playlist(self, smart_id: str) -> None:
        existing = next(
            (p for p in self._smart_store.playlists()
             if p.id == smart_id and isinstance(p, SmartPlaylist)), None,
        )
        if existing is None:
            return
        pl = self._smart_dialog(existing)
        if pl is not None:
            self._smart_store.update(pl)

    def _on_rename_smart_playlist(self, smart_id: str, new_name: str) -> None:
        try:
            self._smart_store.rename(smart_id, new_name)
        except ValueError:
            # Rejected (empty name): revert the inline edit, as Spec 17 does.
            self.playlists_pane.set_playlists(self._playlist_store.playlists())

    def _on_delete_smart_playlist(self, smart_id: str) -> None:
        pl = next((p for p in self._smart_store.playlists() if p.id == smart_id), None)
        if pl is None:
            return
        if self._confirm_delete_playlist(pl.name or tr("Unreadable smart playlist")):
            self._smart_store.delete(smart_id)

    def _on_play_playlist(self, playlist_id: str) -> None:
        pl = self._playlist_store.find(playlist_id)
        if pl is None:
            return
        library = self._library_watcher.library()
        resolved = [
            track
            for track in (library.find(p) for p in pl.track_paths)
            if track is not None
        ]
        if not resolved:
            # Empty or all-missing: play_tracks([]) would clear/stop the live
            # queue, so leave it untouched and toast instead (Spec 17 §Play,
            # TC-17-22).
            self._show_toast(tr("Playlist is empty or all its tracks are missing."))
            return
        self._controller.play_tracks(resolved)

    def _on_play_smart_list(self, tracks: list[Track]) -> None:
        if not tracks:
            # As for an empty playlist: leave the queue alone (Spec 29 §4.5).
            self._show_toast(tr("This list has no songs yet."))
            return
        self._controller.play_tracks(tracks)

    def _on_add_to_playlist(self, playlist_id: str | None, tracks: list[Track]) -> None:
        if playlist_id is None:
            name, ok = QInputDialog.getText(
                self, tr("New playlist"), tr("Playlist name:"),
            )
            if not ok or not name.strip():
                return  # cancelled / empty: no playlist created, no track added
            playlist_id = self._playlist_store.create(name.strip()).id
        for track in tracks:
            self._playlist_store.add_track(playlist_id, track.path)

    def _on_selection_toggled(self, path: Path, new_state: bool) -> None:
        album = self._current_album()
        if album is None:
            return
        old_index = album.track_paths.index(path) if path in album.track_paths else None
        try:
            if new_state:
                album.select(path)
            else:
                album.deselect(path)
        except ValueError as exc:
            QMessageBox.warning(self, tr("Cannot toggle"), str(exc))
            return
        if not new_state and old_index is not None:
            self._last_removal = (album.id, path, old_index)
        elif new_state and self._last_removal is not None and self._last_removal[:2] == (
            album.id, path,
        ):
            self._last_removal = None  # selected again by hand: nothing to undo
        self._refresh_undo_remove()
        self._after_selection_change(album)

    def _after_selection_change(self, album) -> None:
        self._store.schedule_save(album.id)
        self._store.schedule_export(album.id, self._library_watcher.library())
        self.top_bar.set_current(album.id)
        self.library_pane.set_current_album(album)
        self.album_order_pane.set_album(album, list(self._library_watcher.library().tracks))

    def _refresh_undo_remove(self) -> None:
        if self._undo_remove_action is None:
            return  # menu not built yet
        held = self._last_removal
        self._undo_remove_action.setEnabled(
            held is not None and held[0] == self.top_bar.switcher.current_id
        )

    def _on_album_removed_for_undo(self, album_id: UUID) -> None:
        if self._last_removal is not None and self._last_removal[0] == album_id:
            self._last_removal = None
            self._refresh_undo_remove()

    def _on_undo_remove(self) -> None:
        """Spec 04 §Undo the last removal: put the removed song back in place."""
        held = self._last_removal
        album = self._current_album()
        if held is None or album is None or album.id != held[0]:
            return
        _album_id, path, old_index = held
        if album.status != AlbumStatus.DRAFT:
            self._show_toast(tr("Album is approved. Reopen it for editing to put the song back."))
            return
        if len(album.track_paths) >= album.target_count:
            self._show_toast(tr("Album is at target. Raise the count to put the song back."))
            return
        album.restore_track(path, old_index)
        self._last_removal = None
        self._refresh_undo_remove()
        self._after_selection_change(album)

    def _ctrl_z_pressed(self) -> None:
        if self._key_in_text_field():
            return  # the text field's own undo
        self._on_undo_remove()

    def _on_reorder_done(self) -> None:
        album = self._current_album()
        if album is None:
            return
        self._store.schedule_save(album.id)
        self._store.schedule_export(album.id, self._library_watcher.library())

    def _wire_shortcuts(self) -> None:
        """Spec 00 keyboard table — wired in Phase 3A.

        Transport shortcuts (Space / Left / Right / Shift+Left / Shift+Right
        / M) suppress when focus is in a text-input widget so a user typing
        in the album-name editor or target-counter doesn't accidentally
        scrub the player.
        """
        QShortcut(QKeySequence("Ctrl+N"), self, activated=self._on_new_album)
        QShortcut(QKeySequence("Ctrl+Q"), self, activated=self.close)
        QShortcut(QKeySequence("Ctrl+Z"), self, activated=self._ctrl_z_pressed)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._focus_search)
        QShortcut(QKeySequence("F1"), self, activated=self._show_help)
        QShortcut(QKeySequence("Space"), self, activated=self._space_pressed)
        QShortcut(QKeySequence("Left"), self, activated=lambda: self._seek_relative(-5))
        QShortcut(QKeySequence("Right"), self, activated=lambda: self._seek_relative(5))
        QShortcut(QKeySequence("Shift+Left"), self,
                  activated=lambda: self._seek_relative(-30))
        QShortcut(QKeySequence("Shift+Right"), self,
                  activated=lambda: self._seek_relative(30))
        QShortcut(QKeySequence("M"), self, activated=self._toggle_mute)

    def _key_in_text_field(self) -> bool:
        # L8-M3: broadened beyond QLineEdit / QSpinBox / QTextEdit to cover
        # every Qt input that consumes typed characters — QAbstractSpinBox
        # subclasses (QDoubleSpinBox), QDateTimeEdit, and editable
        # QComboBox. Otherwise pressing Space / arrow keys while typing
        # in any of these toggles playback / scrubs.
        w = QApplication.focusWidget()
        if isinstance(w, (QLineEdit, QTextEdit, QAbstractSpinBox, QDateTimeEdit)):
            return True
        # Editable QComboBox: the line edit is a child whose parent is the
        # combo. Walk up one level to recognise the case.
        parent = w.parent() if w is not None else None
        if isinstance(parent, QComboBox) and parent.isEditable():
            return True
        return False

    def _space_pressed(self) -> None:
        if self._key_in_text_field():
            return
        self._controller.toggle()

    def _seek_relative(self, delta: float) -> None:
        if self._key_in_text_field():
            return
        self._player.seek(self._player.position() + delta)

    def _toggle_mute(self) -> None:
        if self._key_in_text_field():
            return
        # Spec 18: set_muted emits muted_changed, which drives _sync_mute_glyph
        # on every TransportBar; no imperative per-bar re-sync needed.
        self._player.set_muted(not self._player.muted())

    def _focus_search(self) -> None:
        """Spec 01 TC-01-25: Ctrl+F puts the cursor in the visible tab's
        library search box, text selected so typing replaces it."""
        tab = self.tabs.currentWidget()
        for name, pane in zip(TAB_NAMES, self._library_panes, strict=True):
            if self._tab_by_name[name] is tab:
                pane.search_box.setFocus(Qt.FocusReason.ShortcutFocusReason)
                pane.search_box.selectAll()
                return

    def _show_help(self) -> None:
        QMessageBox.information(
            self,
            tr("{app} — Keyboard shortcuts", app="Album Builder"),
            tr(
                "Ctrl+N — New album\n"
                "Ctrl+Z — Undo removing a song\n"
                "Ctrl+F — Search the library\n"
                "Ctrl+Q — Quit\n"
                "F1 — This help\n"
                "Ctrl+Shift+M — Mini player / full window\n"
                "Space — Play / pause\n"
                "Left / Right — Seek -5 s / +5 s\n"
                "Shift+Left / Right — Seek -30 s / +30 s\n"
                "M — Mute / unmute\n\n"
                "Transport shortcuts are suppressed while typing in a text field.",
            ),
        )

    # ---- Spec 18: fan-out to both now-playing surfaces ----------------

    def _set_track_all(self, track: Track | None) -> None:
        for s in self._surfaces:
            s.set_track(track)

    def _set_lyrics_all(self, lyrics) -> None:
        for p in self._lyrics_panels:
            p.set_lyrics(lyrics)

    def _set_lyrics_status_all(self, status, percent=None) -> None:
        for p in self._lyrics_panels:
            p.set_status(status, percent=percent)

    def _on_player_state_changed_for_rows(self, state) -> None:
        """Spec 06 TC-06-19: push (active-source, is-playing) into both
        panes so the per-row glyph reflects current player state. Source-
        swaps come through here too, since set_source emits state_changed
        on its ERROR -> STOPPED reset path; cross-row swaps happen inside
        _on_preview_play and the play() call there triggers state_changed.

        Also flips the library-pane row-body cursor (TC-06-26):
        PointingHand when STOPPED (preview-without-play is enabled),
        default cursor otherwise.
        """
        path = self._player.source()
        playing = state == PlayerState.PLAYING
        for pane in self._library_panes:
            pane.set_active_play_state(path, playing)
        self.album_order_pane.set_active_play_state(path, playing)
        stopped = state == PlayerState.STOPPED
        self.library_pane.set_row_body_cursor_for_state(stopped=stopped)
        self.album_order_pane.set_row_body_cursor_for_state(stopped=stopped)

    def _on_row_body_clicked(self, path: Path) -> None:
        """Spec 06 TC-06-20/21/22: row-body click previews-without-playing
        when idle. Suppressed when state is PLAYING / PAUSED / ERROR — the
        active track stays on screen."""
        if self._player.state() != PlayerState.STOPPED:
            return
        track = next(
            (t for t in self._library_watcher.library().tracks if t.path == path),
            None,
        )
        if track is None:
            # Mirrors _on_preview_play's missing-track toast — gives the
            # user feedback when an album-order row points at a track
            # that has vanished from the library since the album was saved.
            self._toast.show_message(tr("Track not in library: {path}", path=path))
            return
        # Spec 18: fan the previewed track to both surfaces so the Player-tab
        # card/lyrics mirror the preview instead of going stale.
        self._set_track_all(track)
        self._sync_lyrics_for_track(track, may_align=False)
        self._previewing = True

    def _show_playing_track(self, state: PlayerState) -> None:
        """Play resumes the loaded song, not the row last clicked, so put the
        loaded song back on screen (Spec 06)."""
        track = self._controller.current_track()
        if state == PlayerState.PLAYING and self._previewing and track is not None:
            self._previewing = False
            self._set_track_all(track)
            self._sync_lyrics_for_track(track)

    def _on_preview_play(self, path: Path) -> None:
        # Spec 15: preview now flows through the controller, the single
        # playback path. The controller applies the Spec 06 load-or-toggle
        # gate (toggle iff this is the active+PLAYING/PAUSED source; reload
        # otherwise, incl. the STOPPED-active and ERROR-active rows). The
        # now-playing pane / lyrics / last-played updates ride current_changed
        # (see _on_player_current_changed); the play-glyph rides state_changed.
        track = next(
            (t for t in self._library_watcher.library().tracks if t.path == path),
            None,
        )
        if track is None:
            self._toast.show_message(tr("Track not in library: {path}", path=path))
            return
        self._controller.preview(track)

    def _on_player_current_changed(self, track: Track | None) -> None:
        """Slot on controller.current_changed (Spec 15). Updates the parts of
        the old inline preview path that track *which* track plays - now
        signal-driven so auto-advance updates them too. The library play-glyph
        is NOT updated here; it rides Player.state_changed (TC-06-19)."""
        self._previewing = False
        if track is None:
            # Queue cleared (play_tracks([]) on a non-empty queue). Spec 18:
            # _set_track_all(None) blanks both cards AND both lyrics panels
            # (each surface's set_track(None) self-clears its own panel), so no
            # separate _set_lyrics_all(None) is needed; clear the tracker too.
            self._set_track_all(None)
            self._tracker.set_lyrics(None)
            self._lyrics_path = None
        else:
            self._set_track_all(track)
            self._sync_lyrics_for_track(track)
            self._state.last_played_track_path = track.path
            self._state_save_timer.start()
        # Pull the Up Next highlight to the queue's current deck slot.
        self.queue_pane.set_current(self._controller.current_position())

    def _on_queue_changed(self, play_order) -> None:
        """Slot on controller.queue_changed (Spec 15). Rebuilds the Up Next
        list and pulls the highlight to the current deck slot - so the staged-
        current highlight appears even on a queue_changed-only event (e.g.
        enqueue-on-empty), not just on current_changed."""
        self.queue_pane.set_queue(play_order)
        self.queue_pane.set_current(self._controller.current_position())

    # ---- Session continuity (Spec 26) --------------------------------

    def _restore_session(self, state: AppState) -> None:
        """Load the saved queue into the controller without playing (§4.3).
        Tries the saved queue, then the single last-played song (TC-06-11),
        then an empty queue; shuffle and repeat load in every case."""
        by_path = {t.path: t for t in self._library_watcher.library().tracks}
        for snap, tracks, position in self._session_candidates(state, by_path):
            try:
                self._controller.restore(snap, tracks, position_seconds=position)
            except ValueError as exc:
                logger.warning("state.json: saved queue not restored (%s)", exc)
                continue
            return

    @staticmethod
    def _session_candidates(state: AppState, by_path: dict[Path, Track]):
        """Yield (snapshot, tracks, position) to restore, best first (§4.3)."""
        saved = state.playback
        shuffle, repeat = saved.shuffle, saved.repeat
        # Step 1: drop entries the library no longer has; remap play order to
        # the survivors, keeping its relative order.
        kept = [i for i, p in enumerate(saved.entries) if p in by_path]
        if kept:
            new_index = {old: new for new, old in enumerate(kept)}
            order = [new_index[i] for i in saved.play_order if i in new_index]
            # Step 2: the current slot if it survived, else the next surviving
            # slot after it in play order, else the last surviving slot.
            position = 0.0
            later = [
                new_index[i] for i in saved.play_order[saved.current:] if i in new_index
            ]
            if saved.play_order[saved.current] in new_index:
                position = state.position_seconds
            current = order.index(later[0]) if later else len(order) - 1
            tracks = [by_path[saved.entries[i]] for i in kept]
            yield (
                QueueSnapshot(
                    tuple(t.path for t in tracks), tuple(order), current,
                    shuffle=shuffle, repeat=repeat,
                ),
                tracks,
                position,
            )
        # Step 3: the single last-played song, at the saved position.
        last = by_path.get(state.last_played_track_path)
        if last is not None:
            yield (
                QueueSnapshot((last.path,), (0,), 0, shuffle=shuffle, repeat=repeat),
                [last],
                state.position_seconds,
            )
        yield QueueSnapshot((), (), -1, shuffle=shuffle, repeat=repeat), [], 0.0

    def _wire_session_saves(self) -> None:
        """Spec 26 §4.4: save on every session change, and every
        POSITION_SAVE_INTERVAL_MS while playing."""
        self._position_save_timer = QTimer(self)
        self._position_save_timer.timeout.connect(self._state_save_timer.start)
        self._player.state_changed.connect(self._on_state_changed_for_saves)
        self._player.seeked.connect(lambda _s: self._state_save_timer.start())
        for signal in (
            self._controller.queue_changed,
            self._controller.current_changed,
            self._controller.shuffle_changed,
            self._controller.repeat_changed,
            self.tabs.currentChanged,
        ):
            signal.connect(lambda *_: self._state_save_timer.start())

    def _on_state_changed_for_saves(self, state: PlayerState) -> None:
        if state == PlayerState.PLAYING:
            self._position_save_timer.start(POSITION_SAVE_INTERVAL_MS)
            return
        self._position_save_timer.stop()
        if state == PlayerState.PAUSED:
            self._state_save_timer.start()

    def _session_position(self) -> float:
        """The position to save. After the queue ends on its own the backend
        stays at the song's end, so a STOPPED player with no resume point
        saves 0 rather than resuming at the very end (§4.4)."""
        if (
            self._player.state() == PlayerState.STOPPED
            and self._player.resume_point() is None
        ):
            return 0.0
        return self._player.position()

    def _sync_lyrics_for_track(self, track: Track, *, may_align: bool = True) -> None:
        """Spec 07: cache hit → READY + load LRC + tracker takes over;
        cache miss → status from compute_status; auto-align if opt-in.

        On every track change the tracker's lyrics are reset (None ⇒ -1)
        before any new Lyrics arrive, so a residual current-line index
        from the previous track can't render against the new track.
        """
        # Spec 18: only the panel writes fan out to both surfaces' lyrics
        # panels; every other line (tracker reset, read_lrc, parse-fail
        # fallthrough, auto-align gate) is unchanged.
        self._lyrics_path = track.path
        self._tracker.set_lyrics(None)
        self._set_lyrics_all(None)
        status = compute_status(track)
        if status == AlignmentStatus.READY:
            lyrics = read_lrc(track.path)
            if lyrics is not None:
                self._set_lyrics_all(lyrics)
                self._tracker.set_lyrics(lyrics)
                self._set_lyrics_status_all(AlignmentStatus.READY)
                return
            # The freshness check passed but the parse just failed — read_lrc
            # already moved the file to .bak; fall through to NOT_YET_ALIGNED.
            status = AlignmentStatus.NOT_YET_ALIGNED
        # A song already aligning or waiting its turn shows that, not the
        # on-disk "not yet aligned" (TC-07-20).
        status = self._alignment.live_status(track.path) or status
        self._set_lyrics_status_all(status)
        if status == AlignmentStatus.NOT_YET_ALIGNED and may_align:
            # L8-M5: auto_align_on_play is gated on the
            # alignment.auto_align_on_play setting (default off, Spec 07
            # opt-in). The method name doesn't reveal the conditional so
            # we surface that here. Calling unconditionally is deliberate.
            self._alignment.auto_align_on_play(track)

    def _lyrics_track(self) -> Track | None:
        """The song the lyrics panels show, which the buttons on them act on.
        Not always the loaded one: a clicked row shows its own lyrics."""
        path = self._lyrics_path
        return None if path is None else self._library_watcher.library().find(path)

    def _on_align_now_clicked(self) -> None:
        """User clicked "Align now" on the lyrics panel."""
        track = self._lyrics_track()
        if track is None:
            self._toast.show_message(tr("No track loaded"))
            return
        # Spec 07 §Alignment job: a one-shot dialog confirms the ~1 GB
        # model download. Once the WhisperX models are cached locally,
        # subsequent alignments run silently. (Pre-fix the dialog fired
        # every click, which was misleading — the download itself is
        # one-off but the prompt suggested a fresh 1 GB hit each time.)
        if not whisperx_models_cached(self._alignment.model_size):
            if not self._confirm_alignment_download():
                return
        self._alignment.start_alignment(track)

    def _on_edit_timing_clicked(self) -> None:
        """Spec 07 TC-07-23: time the current song's lyrics by hand."""
        track = self._lyrics_track()
        if track is None:
            self._toast.show_message(tr("No track loaded"))
            return
        # An out-of-date .lrc still holds the user's times: start from it.
        lyrics = read_lrc(track.path)
        draft = (TimingDraft.from_lyrics(lyrics) if lyrics is not None
                 else TimingDraft.from_text(track.lyrics_text or ""))
        if not draft.lines:
            self._sync_lyrics_for_track(track, may_align=False)
            return

        def save(timed: Lyrics) -> None:
            # A media key can load the song again meanwhile, and that may
            # start aligning it; its result must not replace these times.
            self._alignment.cancel(track.path)
            write_edited_lrc(track.path, timed)

        was_playing = self._player.state() == PlayerState.PLAYING
        self._player.pause()
        player = Player(self)
        player.set_volume(self._player.volume())
        player.set_muted(self._player.muted())
        player.set_source(track.path)
        dialog = LyricTimingDialog(
            track.title, draft, player,
            save=save,
            duration=track.duration_seconds, parent=self,
        )
        # Only one of the two plays at a time, whichever was started last.
        self._player.state_changed.connect(dialog.on_other_player_state)
        player.state_changed.connect(
            lambda state: state == PlayerState.PLAYING and self._player.pause())
        saved = dialog.exec() == QDialog.DialogCode.Accepted
        player.set_source(None)
        dialog.deleteLater()
        player.deleteLater()
        if self._shut_down:
            return  # quit from the tray while the window was open
        shown = self._lyrics_track()
        if saved and shown is not None and shown.path == track.path:
            self._sync_lyrics_for_track(shown, may_align=False)
        if was_playing:
            self._player.play()

    def _confirm_alignment_download(self) -> bool:
        button = QMessageBox.question(
            self,
            tr("Align lyrics — model download"),
            tr(
                "Aligning lyrics uses local ML (Whisper + wav2vec2). On first "
                "use, ~1 GB of model files will download to the HuggingFace "
                "cache at ~/.cache/huggingface/hub/. Subsequent alignments "
                "use the cached models silently. Continue?",
            ),
        )
        return button == QMessageBox.StandardButton.Yes

    def _on_alignment_status(self, path: Path, status: AlignmentStatus) -> None:
        # Only mirror the state to the panel when the change is for the song
        # it shows — a worker emit for another song shouldn't redraw the
        # visible pill.
        if path != self._lyrics_path:
            return
        self._set_lyrics_status_all(status)

    def _on_alignment_progress(self, path: Path, percent: int) -> None:
        if path != self._lyrics_path:
            return
        self._set_lyrics_status_all(AlignmentStatus.ALIGNING, percent=percent)

    def _on_lyrics_ready(self, path: Path, lyrics) -> None:
        if path != self._lyrics_path:
            return
        self._set_lyrics_all(lyrics)
        self._tracker.set_lyrics(lyrics)

    def _on_alignment_error(self, path: Path, msg: str) -> None:
        # Name the song: a slow job can fail after the user has moved on, and
        # an unnamed failure reads as if the current song failed.
        track = self._library_watcher.library().find(path)
        title = track.title if track is not None else path.name
        self._toast.show_message(
            tr("Alignment failed for {title}: {error}", title=title, error=msg)
        )

    def _on_whisperx_missing(self, _path: Path) -> None:
        # Driven by AlignmentService.runtime_missing, never by the (translated)
        # error text (TC-07-17).
        if not self._whisperx_dialog_shown:
            # Anchor the install hint at sys.executable so it lands in the
            # app's own venv regardless of dev-tree vs installed location;
            # bare `pip install` would target the system Python and on
            # PEP 668 distros (openSUSE, Debian 12+) require an extra
            # --break-system-packages flag that doesn't even fix the
            # original problem (the app's venv is a separate site-packages).
            import sys as _sys
            QMessageBox.warning(
                self,
                tr("WhisperX not installed"),
                tr(
                    "Lyrics alignment requires the optional WhisperX runtime.\n"
                    "Install it via:\n\n"
                    "    {python} -m pip install whisperx\n\n"
                    "and restart the app. The first run downloads ~1 GB of model "
                    "files to ~/.cache/album-builder/whisper-models/.",
                    python=_sys.executable,
                ),
            )
            self._whisperx_dialog_shown = True

    def _on_player_error(self, msg: str) -> None:
        self._toast.show_message(msg)
        if self._looks_like_codec_error(msg) and not self._player.codec_dialog_shown():
            QMessageBox.warning(
                self,
                tr("Audio codecs unavailable"),
                tr(
                    "Audio playback failed. This build decodes audio with PyQt6's "
                    "bundled FFmpeg backend, so no separate codec packages are needed "
                    "(the old GStreamer plugins are not used).\n\n"
                    "If playback keeps failing, make sure your audio system (PipeWire "
                    "or PulseAudio) is running, and try another track to rule out a "
                    "corrupt file.",
                ),
            )
            self._player.mark_codec_dialog_shown()

    @staticmethod
    def _looks_like_codec_error(msg: str) -> bool:
        m = msg.lower()
        return any(s in m for s in ("decoder", "codec", "gstreamer", "plugin"))

    # ---- Mini player (Spec 30) -------------------------------------------

    def _build_mini_player(self, placement: Placement | None) -> None:
        self._placement = placement or placement_for(QGuiApplication.instance())
        self._mini_active = False
        self._mini_leaving = False
        # No parent: a child window is transient for MainWindow, which KWin's
        # script skips and the compositor may hide with it.
        self._mini = MiniPlayer(self._player, self._controller, self._play_history)
        self.destroyed.connect(self._mini.deleteLater)
        self._mini.set_on_top_supported(self._placement.supported)
        self._mini.set_on_top(self._state.mini_player.on_top)
        self._mini.expand_requested.connect(self.leave_mini)
        self._mini.close_requested.connect(self._on_mini_close)
        self._mini.on_top_toggled.connect(self._on_mini_pin)
        self._mini_spot_read.connect(self._finish_leave_mini)
        self._tray.watch(self._mini)
        for surface in self._surfaces:
            surface.transport.mini_requested.connect(self.enter_mini)

    def show_initial(self) -> None:
        """Show the window the last session closed in, then schedule the
        update check (Spec 28 §4.5) - whichever window shows."""
        if self._state.mini_player.active:
            self._mini_active = True
            self._show_mini()
        else:
            self.show()
        self._updates.schedule_daily()  # later calls do nothing

    def active_surface(self) -> QWidget:
        """The window in use: tray Show/Hide and MPRIS Raise act on it."""
        return self._mini if self._mini_active else self

    def _raise_active(self) -> None:
        bring_to_front(self.active_surface())

    def enter_mini(self) -> None:
        if self._mini_active:
            return
        self._mini_active = True
        self._state.mini_player.active = True
        self._try_save_state()
        self.hide()
        self._show_mini()

    def _show_mini(self) -> None:
        saved = self._state.mini_player
        self._mini.resize(saved.width, self._mini.height())
        self._mini.show()
        self._placement.apply(self._mini, x=saved.x, y=saved.y, on_top=saved.on_top)

    def leave_mini(self) -> None:
        if not self._mini_active or self._mini_leaving:
            return
        self._mini_leaving = True
        if self._placement.blocks:
            # KWin answers through the journal, up to 1.5 s: off the GUI thread.
            threading.Thread(
                target=lambda: self._mini_spot_read.emit(
                    self._placement.read_position(self._mini)),
                daemon=True,
            ).start()
        else:
            self._finish_leave_mini(self._placement.read_position(self._mini))

    def _finish_leave_mini(self, spot: tuple[int, int] | None) -> None:
        self._remember_mini(spot)
        self._mini_leaving = False
        self._mini_active = False
        self._state.mini_player.active = False
        self._mini.hide()
        bring_to_front(self)
        self._try_save_state()

    def _remember_mini(self, spot: tuple[int, int] | None) -> None:
        """Keep the width and, when the placement answered, the spot."""
        self._state.mini_player.width = self._mini.width()
        if spot is not None:
            self._state.mini_player.x, self._state.mini_player.y = spot

    def _note_mini_closing(self) -> None:
        self._state.mini_player.active = self._mini_active
        if self._mini_active and self._mini.isVisible():
            self._remember_mini(self._placement.read_position(self._mini))
        self._mini.hide()

    def _on_mini_close(self) -> None:
        # Closing the mini player quits, as closing the full window does (§3).
        if self.close():
            QApplication.quit()

    def _on_mini_pin(self, on: bool) -> None:
        self._state.mini_player.on_top = on
        self._placement.apply(self._mini, x=None, y=None, on_top=on)
        self._try_save_state()

    def showEvent(self, e) -> None:
        super().showEvent(e)
        self._unsquash_count = 0
        # L8-H1: apply the restored splitter ratios now that the splitter
        # has its real width. Reapply only once per session — re-shows
        # (minimise->restore) shouldn't re-clamp to the construction-time
        # ratios.
        if self._restore_splitter_sizes:
            self.splitter.setSizes(self._restore_splitter_sizes)
            self._restore_splitter_sizes = []
        if self._startup_notes:
            # One toast for all of them: a second would replace the first.
            self._toast.show_message("\n".join(self._startup_notes), STARTUP_NOTES_MS)
            self._place_toast()
            self._startup_notes = []

    def _place_toast(self) -> None:
        """Along the bottom edge, as tall as its message needs."""
        width = self.width() - 40
        height = max(40, self._toast.heightForWidth(width))
        self._toast.setGeometry(20, self.height() - 20 - height, width, height)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        # Bottom-of-window banner; sits above the bottom edge.
        if hasattr(self, "_toast"):
            self._place_toast()
        if self._is_squashed():
            QTimer.singleShot(0, self._unsquash)
        else:
            self._note_normal_geometry()
        self._state_save_timer.start()

    def _is_squashed(self) -> bool:
        """Whether something outside the app made the window unusably small.

        A desktop window script can skip the minimum size. Perch gave the full
        window the mini player's size on the swap back (Spec 30 INV-16)."""
        return self.width() < MIN_WINDOW_WIDTH or self.height() < MIN_WINDOW_HEIGHT

    def _unsquash(self) -> None:
        """Go back to the last usable size."""
        if (not self._is_squashed() or self._normal_geometry is None
                or self._unsquash_count >= MAX_UNSQUASH):
            return
        self._unsquash_count += 1
        self.resize(self._normal_geometry.size())

    def changeEvent(self, e) -> None:
        super().changeEvent(e)
        if e.type() == QEvent.Type.WindowStateChange:
            # Un-maximising restores the normal size with no resize event
            # while the window reads as normal (KDE Wayland).
            self._note_normal_geometry()

    def _note_normal_geometry(self) -> None:
        """Remember the window's normal geometry, for Spec 26 INV-15.

        Qt's normalGeometry() is not enough: on KDE Wayland the compositor
        resizes the window to the maximised size while it still reads as
        normal, and only then flags it maximised, so normalGeometry()
        reports the maximised size. Keeping the geometry before the last
        size change lets _saved_normal_geometry() skip that resize."""
        if self.windowState() & (
            Qt.WindowState.WindowMaximized
            | Qt.WindowState.WindowFullScreen
            | Qt.WindowState.WindowMinimized
        ):
            return
        geom = self.geometry()
        if self._normal_geometry is not None and geom.size() != self._normal_geometry.size():
            self._prev_normal_geometry = self._normal_geometry
        self._normal_geometry = geom

    def _saved_normal_geometry(self) -> QRect:
        """The size a maximised window returns to when un-maximised."""
        geom = self._normal_geometry or self.normalGeometry()
        if geom.size() == self.size() and self._prev_normal_geometry is not None:
            # The last "normal" size is the maximised one: the compositor's
            # resize before the maximised flag. The one before is the real one.
            geom = self._prev_normal_geometry
        return geom

    def moveEvent(self, e) -> None:
        super().moveEvent(e)
        self._state_save_timer.start()

    def _on_about_to_quit(self) -> None:
        """Save and stop everything when the app quits with this window hidden.

        Quit in the tray menu or the desktop's media controls closes only the
        windows that show, so closeEvent below would not run."""
        if not self._shut_down:
            self.close()

    def closeEvent(self, e) -> None:
        self._shut_down = True
        # Spec 30 §4.3: read the mini player's spot while it still shows (KWin
        # lists only shown windows); the next launch reopens it there.
        self._note_mini_closing()
        # L8-M2: stop the debounced state-save timer first thing so a 250
        # ms tick mid-teardown can't race the synchronous _save_state_now
        # below (and write a stale partial state into state.json).
        self._state_save_timer.stop()
        self._position_save_timer.stop()
        # Spec 26 TC-26-11: read the listening position before Player.stop()
        # below resets it to 0.
        position = self._session_position()
        # Flush all debounced writes before exit (Spec 10). Each step is
        # wrapped so a raise from one (e.g. ENOSPC mid-flush) does not skip
        # the other - window geometry must persist even if the per-album
        # writer queue couldn't drain. L8-H4: collect step failures into
        # one stderr line at the end so the user has something visible
        # to act on rather than a silent stack trace in the log.
        failures: list[str] = []
        # MUSI-0371: let an Add music copy finish; a QThread destroyed while
        # running aborts the process.
        if self._add_music_worker is not None:
            self._add_music_worker.wait()
        if self._duplicate_worker is not None:
            # The scan only reads, so stop it rather than wait for every song.
            self._duplicate_worker.requestInterruption()
            self._duplicate_worker.wait()
        if self._copy_worker is not None:
            # A stopped copy removes what it made, so it leaves no half folder.
            self._copy_worker.requestInterruption()
            self._copy_worker.wait()
        # Spec 28 §6: stop an update check or download; it deletes its
        # temporary file.
        self._updates.shutdown()
        try:
            # Spec 20: drop the bus name (clean relaunch) + remove the cover-art
            # temp file, and hide the tray icon. Self-guarded on the no-op path.
            # Before player.stop(): once unregistered, the STOPPED announcement
            # sends nothing, so shutdown never blocks on a bus send (TC-20-17,
            # MUSI-0367).
            self._mpris.unregister()
            if self._tray.available:
                self._tray.hide()
        except Exception as exc:
            logger.exception("MPRIS/tray teardown failed during closeEvent")
            failures.append(f"mpris teardown: {_redact_home(exc)}")
        try:
            self._player.stop()
        except Exception as exc:
            logger.exception("Player.stop() failed during closeEvent")
            failures.append(f"player.stop: {_redact_home(exc)}")
        try:
            write_audio(AudioSettings(
                volume=self._player.volume(), muted=self._player.muted(),
            ))
        except Exception as exc:
            logger.exception("write_audio() failed during closeEvent")
            failures.append(f"write_audio: {_redact_home(exc)}")
        try:
            self._store.flush()
        except Exception as exc:
            logger.exception("AlbumStore.flush() failed during closeEvent")
            failures.append(f"album-store flush: {_redact_home(exc)}")
        try:
            self._play_history.flush()
        except Exception as exc:
            logger.exception("PlayHistory.flush() failed during closeEvent")
            failures.append(f"play-history flush: {_redact_home(exc)}")
        try:
            # MUSI-0409: the debounce timer never fires once the app has quit.
            self._playlist_store.flush()
        except Exception as exc:
            logger.exception("PlaylistStore.flush() failed during closeEvent")
            failures.append(f"playlist-store flush: {_redact_home(exc)}")
        try:
            self._smart_store.flush()
        except Exception as exc:
            logger.exception("SmartPlaylistStore.flush() failed during closeEvent")
            failures.append(f"smart-playlist-store flush: {_redact_home(exc)}")
        try:
            self._save_state_now(position)
        except Exception as exc:
            logger.exception("save_state_now() failed during closeEvent")
            failures.append(f"save_state: {_redact_home(exc)}")
        if failures:
            import sys as _sys
            print(
                "album-builder: close-event partial failure: " + "; ".join(failures),
                file=_sys.stderr,
            )
        super().closeEvent(e)

    def _try_save_state(self) -> None:
        """_save_state_now for a signal handler: a full or missing drive must
        not close the app."""
        try:
            self._save_state_now()
        except OSError as exc:
            logger.warning("could not save state.json: %s", exc)
            if not self._state_save_failed:
                self._on_save_failed(str(exc))
            self._state_save_failed = True
        else:
            self._state_save_failed = False

    def _on_save_failed(self, error: str) -> None:
        self._show_toast(tr(
            "Your last changes could not be saved: {error}. "
            "The app will try again after your next change and when you close it.",
            error=error,
        ))

    def _save_state_now(self, position: float | None = None) -> None:
        """Write state.json. `position` is the listening position when the
        caller read it already (quit reads it before stopping the player)."""
        # Spec 10 state.json: splitter_sizes are RATIOS, not pixels.
        # QSplitter.sizes() returns pixels; QSplitter.setSizes() interprets
        # any positive ints as ratios and rescales to the actual pane width
        # at restore time. We normalise to a fixed small total so
        # state.json doesn't grow with display DPI - the absolute values
        # would otherwise drift between screens.
        # Not shown yet (a mini-player start): its sizes are still to be restored.
        pixels = self._restore_splitter_sizes or self.splitter.sizes()
        ratios = _hamilton_ratios(pixels, SPLITTER_RATIO_TOTAL)
        # Spec 26: a maximised window keeps the size it returns to when
        # un-maximised, not the full-screen size.
        maximized = self.isMaximized()
        if maximized:
            geom = self._saved_normal_geometry()
        elif self._is_squashed() and self._normal_geometry is not None:
            geom = self._normal_geometry
        else:
            geom = self.geometry()
        self._state.window = WindowState(
            width=geom.width(), height=geom.height(),
            x=geom.x() if maximized else self.x(),
            y=geom.y() if maximized else self.y(),
            splitter_sizes=ratios,
            maximized=maximized,
        )
        playback = self._controller.snapshot()
        if playback.entries:
            self._keep_saved_session = False
        if not self._keep_saved_session:
            self._state.playback = playback
            self._state.position_seconds = (
                self._session_position() if position is None else position
            )
        current_tab = self.tabs.currentWidget()
        self._state.last_tab = next(
            name for name, w in self._tab_by_name.items() if w is current_tab
        )
        save_state(self._project_root, self._state)
