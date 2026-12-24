"""The lyric timing editor - Spec 07 TC-07-23 (MUSI-0417).

One row per lyric line. Space starts the song, then gives the selected line
the moment it is pressed and selects the next line. The window plays through
its own Player, so the main queue cannot move to another song half-way.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

from album_builder.domain.lyric_draft import TimingDraft
from album_builder.domain.lyrics import Lyrics
from album_builder.i18n import tr
from album_builder.services.player import Player, PlayerState

logger = logging.getLogger(__name__)

_TIME, _TEXT = range(2)  # columns
_BACK_SECONDS = 5.0
_SHIFTS = (-0.5, -0.1, 0.1, 0.5)


def _clock(seconds: float | None) -> str:
    """`1:02.3`, or dashes for a line not timed yet."""
    if seconds is None:
        return "-:--.-"
    tenths = int(max(0.0, seconds) * 10 + 0.5)
    minutes, rest = divmod(tenths, 600)
    return f"{minutes}:{rest // 10:02d}.{rest % 10}"


class LyricTimingDialog(QDialog):
    """Edits `draft`; Save hands the timed lyrics to `save`, which may raise
    OSError - the window then stays open, so no tapping is lost."""

    def __init__(self, title: str, draft: TimingDraft, player: Player,
                 save: Callable[[Lyrics], None], duration: float, parent=None) -> None:
        super().__init__(parent)
        self._draft = draft
        self._player = player
        self._save = save
        self._duration = duration
        self._now = -1  # the row being sung, shown bold
        self.setWindowTitle(tr("Edit lyric timing: {title}", title=title))
        self.resize(640, 560)
        layout = QVBoxLayout(self)

        help_label = QLabel(tr(
            "Press Space to start the song. Then press Space as each line begins: "
            "the selected line gets that moment, and the next line is selected."
        ))
        help_label.setWordWrap(True)
        layout.addWidget(help_label)

        self.lines = QTreeWidget(objectName="LyricTimingLines")
        self.lines.setAccessibleName(tr("Lyric lines"))
        self.lines.setHeaderLabels([tr("Time"), tr("Lyric line")])
        self.lines.setRootIsDecorated(False)
        self.lines.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        for line in draft.lines:
            self.lines.addTopLevelItem(QTreeWidgetItem(["", line.text]))
        self.lines.setCurrentItem(self.lines.topLevelItem(0))
        layout.addWidget(self.lines, 1)

        play_row = QHBoxLayout()
        self.btn_play = self._button(tr("Play"), self._toggle, play_row)
        self.btn_back = self._button(tr("Back 5 s"), self._back, play_row)
        self.btn_from_line = self._button(
            tr("Play from this line"), self._play_from_line, play_row)
        self.position_label = QLabel(_clock(0.0))
        play_row.addWidget(self.position_label)
        play_row.addStretch(1)
        self.btn_tap = self._button(tr("Time this line"), self._tap, play_row)
        self.btn_undo = self._button(tr("Undo"), self._undo, play_row)
        layout.addLayout(play_row)

        shift_row = QHBoxLayout()
        shift_row.addWidget(QLabel(tr("Move all lines:")))
        self.shift_buttons = {}
        for delta in _SHIFTS:
            label = (tr("{seconds} s earlier", seconds=-delta) if delta < 0
                     else tr("{seconds} s later", seconds=delta))
            self.shift_buttons[delta] = self._button(
                label, lambda _checked=False, d=delta: self._shift(d), shift_row)
        shift_row.addStretch(1)
        layout.addLayout(shift_row)

        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.save_button = buttons.button(QDialogButtonBox.StandardButton.Save)
        for button in buttons.buttons():
            button.setAutoDefault(False)
        layout.addWidget(buttons)

        # A shortcut wins over a focused button, so Space always means "tap".
        # No auto-repeat: a held key must not time every line at once.
        space = QShortcut(QKeySequence("Space"), self, activated=self._space)
        space.setAutoRepeat(False)
        QShortcut(QKeySequence("Ctrl+Z"), self, activated=self._undo)
        player.position_changed.connect(self._on_position)
        player.state_changed.connect(self._on_state)
        player.error.connect(self._show_error)
        self._refresh()

    # ---- Playback ----------------------------------------------------

    def on_other_player_state(self, state: PlayerState) -> None:
        """The main player was started from outside, for example by a media
        key: stop here rather than play two songs at once."""
        if state == PlayerState.PLAYING:
            self._player.pause()

    def _space(self) -> None:
        if self._player.state() == PlayerState.PLAYING:
            self._tap()
        else:
            self._player.play()

    def _toggle(self) -> None:
        self._player.toggle()

    def _back(self) -> None:
        self._player.seek(self._player.position() - _BACK_SECONDS)

    def _play_from_line(self) -> None:
        seconds = self._draft.times[self._row()]
        if seconds is not None:
            self._player.seek(max(0.0, seconds))
            self._player.play()

    def _on_state(self, state: PlayerState) -> None:
        self.btn_play.setText(tr("Pause") if state == PlayerState.PLAYING else tr("Play"))

    def _on_position(self, seconds: float) -> None:
        self.position_label.setText(_clock(seconds))
        self._mark_now(seconds)

    def _show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.show()

    # ---- Editing -----------------------------------------------------

    def _row(self) -> int:
        return self.lines.indexOfTopLevelItem(self.lines.currentItem())

    def _tap(self) -> None:
        row = self._row()
        self._draft.tap(row, self._player.position())
        following = self.lines.topLevelItem(row + 1)
        if following is not None:
            self.lines.setCurrentItem(following)
            self.lines.scrollToItem(following, QAbstractItemView.ScrollHint.PositionAtCenter)
        self._refresh()

    def _shift(self, delta: float) -> None:
        self._draft.shift(delta)
        self._refresh()

    def _undo(self) -> None:
        self._draft.undo()
        self._refresh()

    def _refresh(self) -> None:
        for row, seconds in enumerate(self._draft.times):
            self.lines.topLevelItem(row).setText(_TIME, _clock(seconds))
        timed = self._draft.any_timed
        self.save_button.setEnabled(timed)
        self.btn_undo.setEnabled(self._draft.changed)
        for button in self.shift_buttons.values():
            button.setEnabled(timed)
        self._mark_now(self._player.position())

    def _mark_now(self, position: float) -> None:
        now = -1
        for row, seconds in enumerate(self._draft.times):
            if seconds is not None and seconds <= position:
                now = row
        if now == self._now:
            return
        for row, bold in ((self._now, False), (now, True)):
            item = self.lines.topLevelItem(row) if row >= 0 else None
            if item is not None:
                # From the list, not the item: an unset item font is Qt's
                # default, which would drop the theme's size.
                font = self.lines.font()
                font.setBold(bold)
                item.setFont(_TEXT, font)
        self._now = now

    def _button(self, text: str, slot: Callable[[], None], row: QHBoxLayout) -> QPushButton:
        button = QPushButton(text)
        button.setAutoDefault(False)  # Enter must not press one by surprise
        button.clicked.connect(slot)
        row.addWidget(button)
        return button

    # ---- Closing -----------------------------------------------------

    def accept(self) -> None:
        end = self._player.duration() or self._duration
        try:
            self._save(self._draft.result(end_time=end))
        except OSError as exc:
            logger.warning("Could not save edited lyric times: %s", exc)
            self._show_error(tr("The lyrics file could not be saved: {error}", error=exc))
            return
        super().accept()

    def reject(self) -> None:
        """Cancel, Esc and the close button all land here."""
        if self._draft.changed and QMessageBox.question(
            self, self.windowTitle(), tr("Close without saving the new times?"),
        ) != QMessageBox.StandardButton.Yes:
            return
        super().reject()
