"""MainWindow integration tests — Spec 06 wiring, Spec 07 lyrics, indie-review fixes."""

from __future__ import annotations

from pathlib import Path

from album_builder.persistence.state_io import AppState
from album_builder.services.album_store import AlbumStore
from album_builder.services.library_watcher import LibraryWatcher
from album_builder.ui.main_window import MainWindow

# `main_window` fixture now lives in tests/ui/conftest.py (test-audit follow-up).


def test_main_window_has_three_panes(main_window) -> None:
    assert main_window.splitter.count() == 3


def test_main_window_library_pane_populated(main_window) -> None:
    assert main_window.library_pane.row_count() == 3


def test_main_window_top_bar_present(main_window) -> None:
    assert main_window.top_bar is not None
    assert main_window.top_bar.objectName() == "TopBar"


def test_main_window_title_includes_version(main_window) -> None:
    # Title shows app + version so users can confirm at a glance which
    # build they're running (matters when the install at
    # ~/.local/share/album-builder/ drifts behind the dev tree).
    from album_builder.version import __version__
    assert main_window.windowTitle() == f"Album Builder v{__version__}"


def test_create_then_select_appears_in_order_pane(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    """End-to-end: create album, toggle a library row, see it in the middle pane."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    a = store.create(name="Test", target_count=3)
    win.top_bar.switcher.set_current(a.id)
    first_track = watcher.library().tracks[0]
    # Drive the toggle through the public signal path the click handler uses:
    win._on_selection_toggled(first_track.path, True)
    assert first_track.path in a.track_paths
    assert win.album_order_pane.list.count() == 1


# Indie-review L7-C1: closeEvent must save window state even if flush() raises.
def test_close_event_saves_state_when_flush_raises(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)
    win.resize(1234, 567)  # known geometry

    def boom() -> None:
        raise OSError("simulated flush failure")
    monkeypatch.setattr(store, "flush", boom)

    from PyQt6.QtGui import QCloseEvent
    win.closeEvent(QCloseEvent())

    # Despite flush() raising, state.json was written with the new geometry.
    state_file = tmp_path / ".album-builder" / "state.json"
    assert state_file.exists()
    import json
    raw = json.loads(state_file.read_text())
    assert raw["window"]["width"] == 1234
    assert raw["window"]["height"] == 567


# Phase 3A — Spec 06 wiring tests.
def test_main_window_owns_player(main_window) -> None:
    from album_builder.services.player import Player
    assert isinstance(main_window._player, Player)


def test_now_playing_pane_replaces_placeholder(main_window) -> None:
    from album_builder.ui.now_playing_pane import NowPlayingPane
    assert isinstance(main_window.now_playing_pane, NowPlayingPane)


# Spec: TC-06-15 — preview-play loads the track as the active source (player-observable).
def test_preview_play_loads_track_into_player(main_window, qtbot) -> None:
    track_paths = [t.path for t in main_window._library_watcher.library().tracks]
    assert track_paths
    main_window._on_preview_play(track_paths[0])
    qtbot.wait(50)
    assert main_window._player.source() == track_paths[0]


def test_preview_play_updates_now_playing_pane(main_window, qtbot) -> None:
    tracks = list(main_window._library_watcher.library().tracks)
    main_window._on_preview_play(tracks[0].path)
    assert main_window.now_playing_pane.card.title_label.text() == tracks[0].title


def test_preview_play_writes_last_played_to_state(main_window, qtbot) -> None:
    tracks = list(main_window._library_watcher.library().tracks)
    main_window._on_preview_play(tracks[0].path)
    assert main_window._state.last_played_track_path == tracks[0].path


def test_preview_play_unknown_path_shows_toast(main_window, tmp_path: Path) -> None:
    main_window.show()
    main_window._on_preview_play(tmp_path / "does-not-exist.mpeg")
    assert main_window._toast.isVisible()
    assert "not in library" in main_window._toast.message_label.text()


# Spec: TC-06-07 — codec error shows the install dialog ONCE per session.
def test_codec_error_shows_one_shot_dialog(main_window, monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(
        "album_builder.ui.main_window.QMessageBox.warning",
        lambda *a, **k: calls.append(a[2]) or 0,
    )
    main_window._on_player_error("Decoder unavailable: gstreamer plugin missing")
    main_window._on_player_error("Decoder unavailable: gstreamer plugin missing")
    assert len(calls) == 1


# Spec: TC-06-07 — negative branch: a non-codec error must NOT show the one-shot dialog.
def test_non_codec_error_does_not_trigger_dialog(main_window, monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(
        "album_builder.ui.main_window.QMessageBox.warning",
        lambda *a, **k: calls.append(a[2]) or 0,
    )
    main_window.show()
    main_window._on_player_error("Track file not found: /a/b.mp3")
    assert calls == []
    assert main_window._toast.isVisible()
    assert "not found" in main_window._toast.message_label.text()


# Spec: TC-06-10 — closeEvent persists audio volume + mute to settings.json.
def test_close_event_writes_audio_settings(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)
    win._player.set_volume(42)
    win._player.set_muted(True)

    from PyQt6.QtGui import QCloseEvent
    win.closeEvent(QCloseEvent())

    from album_builder.persistence.settings import read_audio
    a = read_audio()
    assert a.volume == 42
    assert a.muted is True


# Spec: TC-06-11 — last-played round-trip; pane shows track paused at zero.
def test_state_last_played_restored_on_construct(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    track = next(iter(watcher.library().tracks))
    state = AppState(last_played_track_path=track.path)
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)
    assert win._player.source() == track.path
    # Restored paused at zero, NOT auto-playing.
    from album_builder.services.player import PlayerState
    assert win._player.state() == PlayerState.STOPPED
    assert win.now_playing_pane.card.title_label.text() == track.title


def test_state_last_played_missing_track_does_nothing(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    """If state.json names a track that no longer exists, the player isn't
    loaded — silent recovery, no toast."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    state = AppState(last_played_track_path=tmp_path / "vanished.mp3")
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)
    assert win._player.source() is None
    # No track loaded means metadata labels are blank.
    assert win.now_playing_pane.card.title_label.text() == ""


# ----- Spec 07 lyrics integration ---------------------------------------

# Spec: TC-07-14 — fresh LRC at startup loads "ready" + populates the panel.
def test_main_window_loads_fresh_lrc_on_preview_play(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    track = next(iter(watcher.library().tracks))
    # Seed a fresh LRC next to the audio
    lrc = track.path.with_suffix(".lrc")
    lrc.write_text(
        "[00:00.00]hi\n[00:01.50]there\n", encoding="utf-8",
    )
    import os as _os
    _os.utime(track.path, (track.path.stat().st_atime, lrc.stat().st_mtime - 10))

    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    win._on_preview_play(track.path)

    assert "ready" in win.now_playing_pane.lyrics_panel.status_label.text().lower()
    assert win.now_playing_pane.lyrics_panel.list.count() == 2
    assert win._tracker.lyrics() is not None


# Spec: TC-07-06 — track with no lyrics-eng tag → "no lyrics text" status.
def test_main_window_no_lyrics_text_status(
    qtbot, tmp_path: Path, tracks_dir: Path, tagged_track, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    # Add a track with empty lyrics-eng
    bare = tagged_track("04-no-lyrics.mp3", title="bare", lyrics="")
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    win._on_preview_play(bare)
    assert (
        "no lyrics text"
        in win.now_playing_pane.lyrics_panel.status_label.text().lower()
    )
    assert win.now_playing_pane.lyrics_panel.is_align_button_visible() is False


# Spec: TC-07-13 — auto_align_on_play default off → no worker started.
def test_main_window_auto_align_off_by_default_does_not_start_worker(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    track = next(iter(watcher.library().tracks))
    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    started: list = []
    monkeypatch.setattr(
        win._alignment, "start_alignment", lambda t: started.append(t),
    )
    win._on_preview_play(track.path)
    # Track has lyrics text but no LRC → should NOT auto-start by default.
    assert started == []
    assert (
        "not yet aligned"
        in win.now_playing_pane.lyrics_panel.status_label.text().lower()
    )


# Spec: TC-07-20 - switching to a song that waits its turn shows "waiting",
# not the on-disk "not yet aligned".
def test_main_window_shows_waiting_for_a_queued_song(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    from album_builder.services.alignment_status import AlignmentStatus

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    track = next(iter(watcher.library().tracks))
    win = MainWindow(store, watcher, AppState(), tmp_path)
    qtbot.addWidget(win)
    monkeypatch.setattr(
        win._alignment, "live_status",
        lambda p: AlignmentStatus.QUEUED if p == track.path else None,
    )
    win._on_preview_play(track.path)
    assert "waiting" in win.now_playing_pane.lyrics_panel.status_label.text().lower()


# Spec: TC-07-13 — opt-in auto_align_on_play → worker IS started on play.
def test_main_window_auto_align_on_starts_worker(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    from album_builder.persistence.settings import AlignmentSettings
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    track = next(iter(watcher.library().tracks))
    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)
    win._alignment.update_settings(
        AlignmentSettings(auto_align_on_play=True, model_size="medium.en")
    )

    started: list = []
    monkeypatch.setattr(
        win._alignment, "start_alignment", lambda t: started.append(t),
    )
    win._on_preview_play(track.path)
    assert len(started) == 1


def test_main_window_align_now_confirms_download(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    """Clicking Align now first opens the ~1 GB download confirmation;
    declining must NOT call start_alignment."""
    from PyQt6.QtWidgets import QMessageBox

    from album_builder.services import alignment_service as alignment_service_module
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    # Force "models not cached" by pointing both cache constants at tmp
    # paths — otherwise a developer with WhisperX models in their real
    # cache would silently bypass the dialog and break the test.
    monkeypatch.setattr(
        alignment_service_module, "HF_HUB_CACHE", tmp_path / "hub_empty",
    )
    monkeypatch.setattr(
        alignment_service_module, "TORCH_HUB_CHECKPOINTS", tmp_path / "torch_empty",
    )
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    track = next(iter(watcher.library().tracks))
    state = AppState(last_played_track_path=track.path)
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    started: list = []
    monkeypatch.setattr(
        win._alignment, "start_alignment", lambda t: started.append(t),
    )
    # Decline
    monkeypatch.setattr(
        QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No,
    )
    win._on_align_now_clicked()
    assert started == []

    # Confirm
    monkeypatch.setattr(
        QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes,
    )
    win._on_align_now_clicked()
    assert len(started) == 1


# Spec: TC-07-06 — status pill shows the `aligning... N%` phase during alignment.
def test_main_window_alignment_progress_updates_panel(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    track = next(iter(watcher.library().tracks))
    state = AppState(last_played_track_path=track.path)
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    win._alignment.progress.emit(track.path, 33)
    assert "33%" in win.now_playing_pane.lyrics_panel.status_label.text()


# Spec: TC-07-11 — switching tracks rewires the tracker; old lyrics drop.
def test_main_window_track_switch_clears_old_lyrics(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    tracks = list(watcher.library().tracks)
    # Seed a fresh LRC for track 0 only
    lrc = tracks[0].path.with_suffix(".lrc")
    lrc.write_text("[00:00.00]first\n", encoding="utf-8")
    import os as _os
    _os.utime(
        tracks[0].path, (tracks[0].path.stat().st_atime, lrc.stat().st_mtime - 10),
    )

    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    win._on_preview_play(tracks[0].path)
    assert win._tracker.lyrics() is not None
    win._on_preview_play(tracks[1].path)
    # Track 1 has no LRC → tracker reset to None
    assert win._tracker.lyrics() is None
    assert win.now_playing_pane.lyrics_panel.list.count() == 0


# Indie-review L8-M2: closeEvent must stop the debounced state-save
# timer first thing so a 250 ms timer fire mid-teardown can't race the
# synchronous _save_state_now call (and write a stale partial state).
def test_close_event_stops_state_save_timer(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    win._state_save_timer.start()  # simulate a queued save
    assert win._state_save_timer.isActive()

    from PyQt6.QtGui import QCloseEvent
    win.closeEvent(QCloseEvent())

    assert not win._state_save_timer.isActive(), (
        "closeEvent must stop the state-save timer to avoid a post-close "
        "fire racing the synchronous _save_state_now"
    )


# Indie-review L8-M3: _key_in_text_field must catch QAbstractSpinBox
# subclasses (QDoubleSpinBox), QDateTimeEdit, and editable QComboBox in
# addition to QLineEdit / QSpinBox / QTextEdit. A user typing into one
# of these widgets that pressed Space would otherwise toggle playback.
def test_key_in_text_field_covers_abstract_spinbox(main_window, monkeypatch) -> None:
    from PyQt6.QtWidgets import (
        QApplication,
        QComboBox,
        QDateTimeEdit,
        QDoubleSpinBox,
    )

    # Under the offscreen QPA, focusWidget() often returns None even after
    # setFocus(); guarding the asserts with `if focus == widget` silently
    # skipped the check on CI. Patch focusWidget() to return each widget
    # in turn so the dispatch always exercises the branch under test.
    # QDoubleSpinBox derives from QAbstractSpinBox but not QSpinBox.
    dsb = QDoubleSpinBox(main_window)
    monkeypatch.setattr(QApplication, "focusWidget", staticmethod(lambda: dsb))
    assert main_window._key_in_text_field() is True

    dte = QDateTimeEdit(main_window)
    monkeypatch.setattr(QApplication, "focusWidget", staticmethod(lambda: dte))
    assert main_window._key_in_text_field() is True

    # Editable QComboBox is a text field; non-editable is not.
    combo = QComboBox(main_window)
    combo.setEditable(True)
    monkeypatch.setattr(
        QApplication, "focusWidget", staticmethod(lambda: combo.lineEdit()),
    )
    assert main_window._key_in_text_field() is True


# Indie-review L8-M1: _save_state_now's pixel-ratio rounding must
# preserve sum=SPLITTER_RATIO_TOTAL across pathological splits.
# Pixel ratios [1, 1, 1500] previously rounded to [1, 1, 13] (sum 15);
# Hamilton's largest-remainder method preserves the spec sum.
def test_save_state_pixel_ratio_rounding_preserves_total(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    state = AppState()
    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    # Stub the splitter to report pathological pixel sizes.
    monkeypatch.setattr(win.splitter, "sizes", lambda: [1, 1, 1500])

    win._save_state_now()

    from album_builder.ui.main_window import SPLITTER_RATIO_TOTAL
    assert sum(win._state.window.splitter_sizes) == SPLITTER_RATIO_TOTAL, (
        f"splitter ratios must sum to {SPLITTER_RATIO_TOTAL}; got "
        f"{win._state.window.splitter_sizes}"
    )


# Indie-review L8-H1: setSizes runs at construction-time before splitter
# is shown — Qt renormalises ratios against the current actual width
# (near zero or sizeHint-driven). Defer to a post-show callback so the
# saved ratios apply against real pane widths.
def test_splitter_setSizes_deferred_until_visible(
    qtbot, tmp_path: Path, tracks_dir: Path, monkeypatch,
) -> None:
    """The MainWindow constructor must NOT call splitter.setSizes
    synchronously (since the splitter has no real width yet). Either
    a QTimer.singleShot(0, ...) or a showEvent override is acceptable;
    we assert by checking that the deferred setSizes runs once the
    window is shown."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))

    set_sizes_calls: list[list[int]] = []
    real_set_sizes = None

    store = AlbumStore(tmp_path / "Albums")
    watcher = LibraryWatcher(tracks_dir)
    state = AppState()
    state.window.splitter_sizes = [4, 5, 4]  # custom restored ratios

    win = MainWindow(store, watcher, state, tmp_path)
    qtbot.addWidget(win)

    real_set_sizes = win.splitter.setSizes

    def tracking(sizes):
        set_sizes_calls.append(list(sizes))
        return real_set_sizes(sizes)

    monkeypatch.setattr(win.splitter, "setSizes", tracking)

    # Show triggers the deferred setSizes via showEvent (synchronous).
    win.show()
    qtbot.waitExposed(win)

    assert any(sizes == [4, 5, 4] for sizes in set_sizes_calls), (
        f"deferred setSizes must apply restored ratios after show; got "
        f"{set_sizes_calls}"
    )


# Tier 3 (L8-privacy): closeEvent failure-summary stderr line scrubs
# `$HOME` -> `~` so a desktop launcher that redirects stderr to a shared
# journal doesn't leak the username via embedded paths from os-level
# exception messages.
def test_redact_home_replaces_home_with_tilde(monkeypatch) -> None:
    from album_builder.ui.main_window import _redact_home

    home = Path.home()
    msg = f"OSError: [Errno 13] Permission denied: '{home}/Albums/foo.json'"
    redacted = _redact_home(msg)
    assert str(home) not in redacted
    assert "~/Albums/foo.json" in redacted


def test_redact_home_passes_through_when_home_absent() -> None:
    """Strings that don't contain the home path round-trip unchanged."""
    from album_builder.ui.main_window import _redact_home

    assert _redact_home("ENOSPC: write failed") == "ENOSPC: write failed"
    assert _redact_home(ValueError("oops")) == "oops"


# Spec 09 §Errors + main_window.py:353-371 — _on_approve has an outer
# `except Exception` catch-all so PyQt6 doesn't escalate uncaught slot
# exceptions to qFatal. A regression that drops this branch would crash
# the app on any non-OSError-family failure during approve.
def test_on_approve_catches_unexpected_exception(main_window, monkeypatch) -> None:
    from PyQt6.QtWidgets import QMessageBox

    # Stub the modal dialog: addButton returns real QPushButtons (Qt-owned);
    # we record them so the exec()->clickedButton() loop synthesises an
    # "Approve and generate report" click without spinning the event loop.
    add_calls: list = []
    orig_add = QMessageBox.addButton

    def _record_add(self, *a, **kw):
        btn = orig_add(self, *a, **kw)
        add_calls.append(btn)
        return btn

    monkeypatch.setattr(QMessageBox, "addButton", _record_add)
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    monkeypatch.setattr(
        QMessageBox, "clickedButton",
        lambda self: add_calls[0] if add_calls else None,
    )

    # Capture QMessageBox.critical (catch-all uses .critical, not .warning).
    critical_calls: list[tuple] = []
    monkeypatch.setattr(
        QMessageBox, "critical",
        staticmethod(lambda *a, **kw: critical_calls.append(a) or 0),
    )

    # Make _store.approve raise something the (FileNotFoundError, ValueError,
    # OSError, ExportFailed) tuple does NOT match.
    def _raise(*a, **kw) -> None:
        raise RuntimeError("simulated unexpected approve failure")

    album = main_window._store.create(name="boom-album", target_count=1)
    monkeypatch.setattr(main_window._store, "approve", _raise)

    main_window._on_approve(album.id)

    # Catch-all branch fired: critical dialog shown with type + message.
    assert len(critical_calls) == 1
    _parent, title, body = critical_calls[0][:3]
    assert title == "Cannot approve"
    assert "RuntimeError" in body
    assert "simulated unexpected approve failure" in body

    # Toast surfaced the type name (not the full message — that goes in
    # the modal). Assert on the label text rather than isVisible(): the
    # fixture's MainWindow isn't .show()n, so visibility cascades report
    # False even after _toast.show() runs; show_message sets the text
    # unconditionally and is the right signal.
    toast_text = main_window._toast.message_label.text()
    assert "Approve failed" in toast_text
    assert "RuntimeError" in toast_text

    # finally: block re-enabled the approve button.
    assert main_window.top_bar.btn_approve.isEnabled()


# Spec: TC-02-06 - an invalid name typed in the name box shows a warning and
# reverts the box; the error must not escape the Qt slot (MUSI-0399).
def test_rename_invalid_name_warns_and_reverts(main_window, monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(
        "album_builder.ui.main_window.QMessageBox.warning",
        lambda *a, **k: calls.append(a[1]) or 0,
    )
    a = main_window._store.create(name="Keep", target_count=3)
    main_window.top_bar.switcher.set_current(a.id)
    main_window._on_rename(a.id, "Demo - 2026-11-05")
    assert len(calls) == 1
    assert a.name == "Keep"
    assert main_window.top_bar.name_edit.text() == "Keep"


# Spec: Spec 08 User-visible behavior - a rename refreshes the exported lists. The
# old name stayed in them until the next change to the album.
def test_rename_refreshes_the_exported_lists(main_window, monkeypatch) -> None:
    a = main_window._store.create(name="Before", target_count=3)
    exported = []
    monkeypatch.setattr(
        main_window._store, "schedule_export", lambda album_id, _library: exported.append(album_id)
    )
    main_window._on_rename(a.id, "Before")  # focus left the box: nothing changed
    assert exported == []
    main_window._on_rename(a.id, "After")
    assert exported == [a.id]


# Spec: TC-04-12 - committing the unchanged target schedules no save.
def test_unchanged_target_schedules_nothing(main_window, monkeypatch) -> None:
    a = main_window._store.create(name="T", target_count=5)
    saves = []
    monkeypatch.setattr(main_window._store, "schedule_save", saves.append)
    main_window._on_target(a.id, 5)
    assert saves == []


# Spec: TC-01-10 - a failed rescan is shown to the user, naming the error.
def test_library_scan_failure_shows_toast(main_window, monkeypatch) -> None:
    shown = []
    monkeypatch.setattr(main_window, "_show_toast", shown.append)
    main_window._library_watcher.scan_failed.emit("Permission denied: a.mp3")
    assert len(shown) == 1 and "a.mp3" in shown[0]


# Spec: TC-02-16 - deleting the current album switches the whole window to
# the alphabetically-first remaining album: switcher, name box and panes
# agree. The store's current id was never set by the UI, so the window was
# told "None" while the switcher pill still named another album (MUSI-0403).
def test_delete_current_album_switches_to_first_remaining(main_window, monkeypatch) -> None:
    from PyQt6.QtWidgets import QMessageBox

    monkeypatch.setattr(
        "album_builder.ui.main_window.QMessageBox.question",
        lambda *a, **k: QMessageBox.StandardButton.Yes,
    )
    a = main_window._store.create(name="Alpha", target_count=3)
    b = main_window._store.create(name="Beta", target_count=3)
    main_window.top_bar.switcher.set_current(b.id)
    main_window._on_delete_album(b.id)
    assert main_window.top_bar.switcher.current_id == a.id
    assert main_window.top_bar.name_edit.text() == "Alpha"
    assert main_window._current_album() is a


# Spec: TC-07-17 - an alignment failure names the song it was for (a slow
# job may fail after the user moved to another song; review SC1.2).
def test_alignment_error_names_the_song(main_window, monkeypatch) -> None:
    shown = []
    monkeypatch.setattr(main_window._toast, "show_message", shown.append)
    track = main_window._library_watcher.library().tracks[0]
    main_window._on_alignment_error(track.path, "boom")
    assert track.title in shown[0] and "boom" in shown[0]
