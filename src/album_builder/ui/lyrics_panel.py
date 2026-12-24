"""Lyrics panel widget — Spec 07.

Status pill + scrolling 3-line lyrics list + "Align now" and "Edit timing" buttons.
The panel is purely a view: it consumes signals from `LyricsTracker`
(line index) and `AlignmentService` (status / progress) and renders.

Per-line styling (past/now/future) is applied programmatically via
`setForeground` and a bold font on the active item — `QListWidgetItem`
is painted by a delegate and doesn't pick up QSS attribute selectors
the way `QWidget` properties do, so colour comes from the `Palette`
the panel is constructed with rather than from a stylesheet rule.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QFont
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from album_builder.domain.lyrics import Lyrics
from album_builder.i18n import tr
from album_builder.services.alignment_status import AlignmentStatus, status_label
from album_builder.ui.theme import Palette


class LyricsPanel(QFrame):
    """Right-pane lyrics surface."""

    align_now_requested = pyqtSignal()
    edit_timing_requested = pyqtSignal()

    def __init__(self, palette: Palette | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("LyricsPanel")
        # Spec 07 TC-07-16: minimum height pins the floor (the v0.4.0
        # fixed-height value), not the ceiling — the panel grows with the
        # right pane below the now-playing metadata. Pre-amendment this
        # was setFixedHeight(150), which stranded the lyrics in 150 px no
        # matter how tall the window got.
        self.setMinimumHeight(150)
        # L7-M1: callers should pass an explicit palette so a v2 theme
        # switch propagates here. The default fallback to
        # `Palette.dark_colourful()` is retained for backwards-compat
        # with construction-without-palette tests; production callsites
        # in NowPlayingPane now thread the active palette explicitly.
        self._palette = palette or Palette.dark_colourful()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 6, 8, 8)
        outer.setSpacing(4)

        # Top row: status pill + Align-now button
        top = QHBoxLayout()
        top.setSpacing(6)
        self.status_label = QLabel(objectName="LyricsStatus")
        self.status_label.setText(status_label(AlignmentStatus.NO_LYRICS_TEXT))
        top.addWidget(self.status_label, stretch=1)
        self.align_button = QPushButton(tr("Align now"), objectName="LyricsAlignNow")
        self.align_button.setVisible(False)
        self.align_button.clicked.connect(self.align_now_requested.emit)
        top.addWidget(self.align_button)
        self.edit_button = QPushButton(tr("Edit timing"), objectName="LyricsEditTiming")
        self.edit_button.setVisible(False)
        self.edit_button.clicked.connect(self.edit_timing_requested.emit)
        top.addWidget(self.edit_button)
        outer.addLayout(top)

        # Lyrics list (3 lines visible at default size)
        self.list = QListWidget(objectName="LyricsList")
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        outer.addWidget(self.list, stretch=1)

        self._current_index: int = -1
        # Track desired visibility independently of Qt's `QWidget.isVisible()`
        # so callers (and tests) can ask "would this be visible if the
        # window were shown?" without forcing a real `show()`.
        self._align_button_should_show = False

    # ---- Public API -------------------------------------------------

    def set_lyrics(self, lyrics: Lyrics | None) -> None:
        self.list.clear()
        if lyrics is None:
            return
        for line in lyrics.lines:
            item = QListWidgetItem(line.text)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setData(Qt.ItemDataRole.UserRole, line)
            self.list.addItem(item)
        self._current_index = -1
        self._restyle_items()

    def set_status(self, status: AlignmentStatus, percent: int | None = None) -> None:
        self.status_label.setText(status_label(status, percent))
        # Only NOT_YET_ALIGNED and FAILED expose an Align-now affordance —
        # the user has lyrics text + no fresh LRC and wants to retry.
        self._align_button_should_show = status in (
            AlignmentStatus.NOT_YET_ALIGNED,
            AlignmentStatus.FAILED,
        )
        self.align_button.setVisible(self._align_button_should_show)
        # Hand timing works on finished times, and from plain lyrics too, so
        # it needs no WhisperX. Not while aligning: that would overwrite it.
        self.edit_button.setVisible(
            self._align_button_should_show or status == AlignmentStatus.READY)

    def set_current_line(self, index: int) -> None:
        if index == self._current_index:
            return
        old_index = self._current_index
        self._current_index = index
        # L7-H4: every item whose past/now/future class flipped lies in
        # the inclusive index range [min(old,new), max(old,new)]; restyle
        # only those rows. For the hot forward-by-one tick this is two
        # items; backward seeks scale with the jump distance, not the
        # full list. Spec 07's "tick is O(1)" budget held downstream of
        # an O(1) tracker by restyling only the affected rows here.
        lo = max(0, min(old_index, index))
        hi = max(old_index, index)
        if hi >= 0:
            self._restyle_at(set(range(lo, hi + 1)))
        if 0 <= index < self.list.count():
            self.list.scrollToItem(
                self.list.item(index),
                QListWidget.ScrollHint.PositionAtCenter,
            )

    def current_line(self) -> int:
        return self._current_index

    def set_palette(self, palette: Palette) -> None:
        """Spec 19: adopt a new theme palette and repaint the per-line lyric
        colours (past/now/future brushes are computed imperatively from the
        palette, so they don't follow the global stylesheet swap)."""
        self._palette = palette
        self._restyle_items()

    def is_align_button_visible(self) -> bool:
        """Logical visibility — survives offscreen test widgets where Qt's
        own `isVisible()` returns False until the parent is `show()`-n."""
        return self._align_button_should_show

    def palette_for_lyrics(self) -> Palette:
        """Public accessor for the palette bound at construction. Lets
        external callers (parent widget, tests) verify which palette
        instance the panel is using before relying on its colour roles."""
        return self._palette

    def line_state(self, index: int) -> str:
        """Return "past" / "now" / "future" for the item at `index`. Tests
        use this to assert the styling pass without screen-scraping QColor."""
        if not 0 <= index < self.list.count():
            return ""
        if index < self._current_index:
            return "past"
        if index == self._current_index:
            return "now"
        return "future"

    # ---- Internal ---------------------------------------------------

    def _restyle_items(self) -> None:
        # Full-list restyle path — used on initial population and when the
        # whole row set has changed (set_lyrics). For the hot crossing path
        # in set_current_line, prefer _restyle_at({...}) (L7-H4).
        self._restyle_at(set(range(self.list.count())))

    def _restyle_at(self, indices: set[int]) -> None:
        if not indices:
            return
        # Spec 07 TC-07-15: now → accent_warm bold; past → text_disabled;
        # future → text_tertiary. The Palette is the single source of these
        # tokens — no hex literals here.
        p = self._palette
        past_brush = QBrush(QColor(p.text_disabled))
        future_brush = QBrush(QColor(p.text_tertiary))
        now_brush = QBrush(QColor(p.accent_warm))

        # L7-H1: derive the per-item font from the list's font so Spec 11
        # typography (font-family, point size) is preserved across the
        # styling pass; the previous `QFont()` constructed a Qt-default
        # font that dropped both. Only the bold property is mutated.
        base_font = self.list.font()

        count = self.list.count()
        for i in indices:
            if not (0 <= i < count):
                continue
            item = self.list.item(i)
            f = QFont(base_font)
            if i < self._current_index:
                item.setForeground(past_brush)
                f.setBold(False)
            elif i == self._current_index:
                item.setForeground(now_brush)
                f.setBold(True)
            else:
                item.setForeground(future_brush)
                f.setBold(False)
            item.setFont(f)
        self.list.viewport().update()
