"""The lyric timing editor - Spec 07 TC-07-23."""

from __future__ import annotations

import os

import pytest
from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QShortcut
from PyQt6.QtWidgets import QDialog, QMessageBox

from album_builder.domain.lyric_draft import TimingDraft
from album_builder.domain.lyrics import LyricLine, Lyrics
from album_builder.persistence.lrc_io import read_lrc
from album_builder.services.alignment_status import AlignmentStatus
from album_builder.services.player import PlayerState
from album_builder.ui import main_window as main_window_module
from album_builder.ui.lyric_timing_dialog import LyricTimingDialog
from album_builder.ui.lyrics_panel import LyricsPanel


class FakePlayer(QObject):
    """A Player whose clock the test sets."""

    position_changed = pyqtSignal(float)
    state_changed = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self.now = 0.0
        self._state = PlayerState.STOPPED

    def position(self) -> float:
        return self.now

    def duration(self) -> float:
        return 60.0

    def state(self) -> PlayerState:
        return self._state

    def _set(self, state: PlayerState) -> None:
        self._state = state
        self.state_changed.emit(state)

    def play(self) -> None:
        self._set(PlayerState.PLAYING)

    def pause(self) -> None:
        self._set(PlayerState.PAUSED)

    def toggle(self) -> None:
        self.pause() if self._state == PlayerState.PLAYING else self.play()

    def seek(self, seconds: float) -> None:
        self.now = max(0.0, seconds)
        self.position_changed.emit(self.now)


@pytest.fixture
def editor(qtbot, monkeypatch):
    # Teardown closes the window, and unsaved times would ask and wait.
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    saved: list[Lyrics] = []
    player = FakePlayer()
    dlg = LyricTimingDialog(
        "Song", TimingDraft.from_text("one\ntwo\nthree"), player, saved.append, 60.0)
    dlg.saved = saved
    dlg.fake = player
    qtbot.addWidget(dlg)
    with qtbot.waitActive(dlg):
        dlg.show()
    return dlg


def _times(dlg) -> list[str]:
    return [dlg.lines.topLevelItem(i).text(0) for i in range(dlg.lines.topLevelItemCount())]


def _space(qtbot, dlg) -> None:
    qtbot.keyClick(dlg.focusWidget() or dlg, Qt.Key.Key_Space)


# Spec: TC-07-23
def test_space_starts_the_song_then_times_each_line(qtbot, editor) -> None:
    assert not editor.save_button.isEnabled()
    _space(qtbot, editor)
    assert editor.fake.state() == PlayerState.PLAYING
    assert _times(editor) == ["-:--.-"] * 3, "the first press only starts the song"
    for moment in (3.0, 7.5, 61.2):
        editor.fake.now = moment
        _space(qtbot, editor)
    assert _times(editor) == ["0:03.0", "0:07.5", "1:01.2"]
    editor.save_button.click()
    assert [ln.time_seconds for ln in editor.saved[0].lines] == [3.0, 7.5, 61.2]
    assert editor.result() == QDialog.DialogCode.Accepted


# Spec: TC-07-23 - Space must tap even when a button was the last thing used.
def test_space_taps_while_a_button_has_the_focus(qtbot, editor) -> None:
    editor.fake.play()
    editor.fake.now = 4.0
    editor.btn_back.setFocus()
    _space(qtbot, editor)
    assert _times(editor)[0] == "0:04.0"
    assert editor.fake.now == 4.0, "the focused button was pressed too"


# Spec: TC-07-23
def test_move_all_lines_and_undo(editor) -> None:
    editor.fake.now = 2.0
    editor.btn_tap.click()
    editor.shift_buttons[0.5].click()
    assert _times(editor)[0] == "0:02.5"
    editor.btn_undo.click()
    assert _times(editor)[0] == "0:02.0"


# Spec: TC-07-23
def test_a_failed_save_keeps_the_window_and_the_times(editor) -> None:
    def refuse(_lyrics) -> None:
        raise PermissionError("read-only drive")

    editor._save = refuse
    editor.btn_tap.click()
    editor.save_button.click()
    assert editor.isVisible()
    assert "read-only drive" in editor.error_label.text()
    assert _times(editor)[0] == "0:00.0"


# Spec: TC-07-23
def test_closing_with_new_times_asks_first(monkeypatch, editor) -> None:
    asked = []

    def answer(button):
        return lambda *a, **k: asked.append(1) or button

    monkeypatch.setattr(QMessageBox, "question", answer(QMessageBox.StandardButton.No))
    editor.btn_tap.click()
    editor.reject()
    assert editor.isVisible() and asked == [1]
    monkeypatch.setattr(QMessageBox, "question", answer(QMessageBox.StandardButton.Yes))
    editor.close()
    assert not editor.isVisible()
    assert editor.saved == []


# Spec: TC-07-23
def test_the_main_player_starting_pauses_the_editor(editor) -> None:
    editor.fake.play()
    editor.on_other_player_state(PlayerState.PLAYING)
    assert editor.fake.state() == PlayerState.PAUSED


# Spec: TC-07-23
@pytest.mark.parametrize("status, visible", [
    (AlignmentStatus.NO_LYRICS_TEXT, False),
    (AlignmentStatus.NOT_YET_ALIGNED, True),
    (AlignmentStatus.QUEUED, False),
    (AlignmentStatus.ALIGNING, False),
    (AlignmentStatus.READY, True),
    (AlignmentStatus.FAILED, True),
    (AlignmentStatus.AUDIO_TOO_SHORT, False),
])
def test_edit_timing_button_follows_the_status(qtbot, status, visible) -> None:
    panel = LyricsPanel()
    qtbot.addWidget(panel)
    panel.set_status(status)
    assert panel.edit_button.isVisibleTo(panel) is visible


def _open_editor(win, monkeypatch, act) -> None:
    """Click Edit timing; `act` stands in for the user inside the window."""
    monkeypatch.setattr(main_window_module.LyricTimingDialog, "exec", act)
    win.now_playing_pane.lyrics_panel.edit_button.click()


# Spec: TC-07-23
def test_saved_times_show_in_both_lyrics_panels(
    main_window, monkeypatch,
) -> None:
    song = next(t for t in main_window._library_watcher.library().tracks if t.lyrics_text)
    main_window._on_preview_play(song.path)

    def act(dialog) -> int:
        assert dialog.parent() is main_window
        assert dialog._player is not main_window._player
        assert dialog._player.source() == song.path
        dialog._draft.tap(0, 0.4)
        dialog.accept()
        return dialog.result()

    _open_editor(main_window, monkeypatch, act)
    assert read_lrc(song.path).lines[0].time_seconds == pytest.approx(0.4)
    assert main_window._tracker.lyrics().lines[0].time_seconds == pytest.approx(0.4)
    for panel in main_window._lyrics_panels:
        assert panel.list.count() == len(read_lrc(song.path).lines)
        assert "ready" in panel.status_label.text().lower()


def _songs(win):
    return [t for t in win._library_watcher.library().tracks if t.lyrics_text]


# Spec: TC-07-24 - the loaded song used to be opened, aligned and saved instead.
def test_the_buttons_act_on_the_song_shown(main_window, monkeypatch) -> None:
    loaded, clicked = _songs(main_window)[:2]
    main_window._on_preview_play(loaded.path)
    main_window._player.stop()
    main_window._on_row_body_clicked(clicked.path)
    opened = []

    def act(dialog) -> int:
        opened.append(dialog._player.source())
        return QDialog.DialogCode.Rejected

    _open_editor(main_window, monkeypatch, act)
    assert opened == [clicked.path]
    monkeypatch.setattr(main_window_module, "whisperx_models_cached", lambda _size: True)
    aligned = []
    monkeypatch.setattr(main_window._alignment, "start_alignment", aligned.append)
    main_window.now_playing_pane.lyrics_panel.align_button.click()
    assert [t.path for t in aligned] == [clicked.path]


# Spec: TC-07-24
def test_alignment_news_for_the_loaded_song_leaves_the_shown_one_alone(main_window) -> None:
    loaded, clicked = _songs(main_window)[:2]
    main_window._on_preview_play(loaded.path)
    main_window._player.stop()
    main_window._on_row_body_clicked(clicked.path)
    main_window._alignment.lyrics_ready.emit(
        loaded.path, Lyrics(lines=(LyricLine(0.0, "from the other song"),)))
    main_window._alignment.status_changed.emit(loaded.path, AlignmentStatus.READY)
    panel = main_window.now_playing_pane.lyrics_panel
    assert panel.list.count() == 0
    assert "not yet aligned" in panel.status_label.text().lower()


# Spec: TC-07-23
def test_only_one_player_plays_and_the_main_one_carries_on(main_window, monkeypatch) -> None:
    song = _songs(main_window)[0]
    main_window._on_preview_play(song.path)
    main = main_window._player
    calls = []
    monkeypatch.setattr(main, "state", lambda: PlayerState.PLAYING)
    monkeypatch.setattr(main, "pause", lambda: calls.append("main pause"))
    monkeypatch.setattr(main, "play", lambda: calls.append("main play"))

    def act(dialog) -> int:
        assert calls == ["main pause"]
        dialog._player.state_changed.emit(PlayerState.PLAYING)
        assert calls == ["main pause", "main pause"]
        monkeypatch.setattr(dialog._player, "pause", lambda: calls.append("editor pause"))
        main.state_changed.emit(PlayerState.PLAYING)
        assert calls[-1] == "editor pause"
        return QDialog.DialogCode.Rejected

    _open_editor(main_window, monkeypatch, act)
    assert calls[-1] == "main play"


# Spec: TC-07-23
def test_saving_cancels_an_alignment_of_the_song(main_window, monkeypatch) -> None:
    song = _songs(main_window)[0]
    main_window._on_preview_play(song.path)
    cancelled = []
    monkeypatch.setattr(main_window._alignment, "cancel", cancelled.append)

    def act(dialog) -> int:
        dialog._draft.tap(0, 0.4)
        dialog.accept()
        return dialog.result()

    _open_editor(main_window, monkeypatch, act)
    assert cancelled == [song.path]


# Spec: TC-07-23
def test_quitting_with_the_window_open_does_not_play_again(main_window, monkeypatch) -> None:
    main_window._on_preview_play(_songs(main_window)[0].path)
    played = []
    monkeypatch.setattr(main_window._player, "state", lambda: PlayerState.PLAYING)
    monkeypatch.setattr(main_window._player, "play", lambda: played.append(1))

    def act(dialog) -> int:
        main_window.close()
        return QDialog.DialogCode.Rejected

    _open_editor(main_window, monkeypatch, act)
    assert played == []


# Spec: TC-07-23
def test_a_held_space_counts_once(editor) -> None:
    space = next(s for s in editor.findChildren(QShortcut) if s.key().toString() == "Space")
    assert not space.autoRepeat()


# Spec: TC-07-23
def test_an_out_of_date_lyrics_file_is_the_starting_point(main_window, monkeypatch) -> None:
    song = next(t for t in main_window._library_watcher.library().tracks if t.lyrics_text)
    lrc = song.path.with_suffix(".lrc")
    lrc.write_text("[00:07.00]my own line\n", encoding="utf-8")
    old = song.path.stat().st_mtime - 100
    os.utime(lrc, (old, old))
    main_window._on_preview_play(song.path)
    seen = []

    def act(dialog) -> int:
        seen.extend(dialog._draft.lines)
        return QDialog.DialogCode.Rejected

    _open_editor(main_window, monkeypatch, act)
    assert seen == [LyricLine(7.0, "my own line")]
    assert lrc.read_text(encoding="utf-8") == "[00:07.00]my own line\n"
