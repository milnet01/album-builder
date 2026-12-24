"""Lyric times being edited by hand - Spec 07 TC-07-21 (MUSI-0417).

Pure logic: no Qt, no I/O. The lines and their order never change here, only
their times.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from album_builder.domain.lyric_timing import fill_gaps
from album_builder.domain.lyrics import LyricLine, Lyrics


class TimingDraft:
    """Lyric lines with a time each, or None for a line not timed yet.

    A shifted time may be below zero in the draft, so moving the lines back
    again restores it. `result` never returns one below zero.
    """

    def __init__(self, lines: tuple[LyricLine, ...], times: list[float | None]) -> None:
        self.lines = lines
        self.times = times
        self._undo: list[list[float | None]] = []

    @classmethod
    def from_lyrics(cls, lyrics: Lyrics) -> TimingDraft:
        return cls(lyrics.lines, [line.time_seconds for line in lyrics.lines])

    @classmethod
    def from_text(cls, text: str) -> TimingDraft:
        """Plain lyrics: every non-blank line, none of them timed."""
        lines = tuple(LyricLine(0.0, ln.rstrip()) for ln in text.splitlines() if ln.strip())
        return cls(lines, [None] * len(lines))

    def tap(self, index: int, seconds: float) -> None:
        """Line `index` starts at `seconds`.

        The newest tap wins: an earlier line timed after it, or a later line
        timed before it, moves to the same moment, so the order holds.
        """
        self._remember()
        for i, t in enumerate(self.times):
            if t is None:
                continue
            if i < index:
                self.times[i] = min(t, seconds)
            elif i > index:
                self.times[i] = max(t, seconds)
        self.times[index] = seconds

    def shift(self, delta: float) -> None:
        """Move every timed line by `delta` seconds."""
        self._remember()
        self.times = [None if t is None else t + delta for t in self.times]

    def undo(self) -> None:
        """Take back the last tap or shift; nothing to take back is fine."""
        if self._undo:
            self.times = self._undo.pop()

    @property
    def changed(self) -> bool:
        return bool(self._undo)

    @property
    def any_timed(self) -> bool:
        return any(t is not None for t in self.times)

    def result(self, *, end_time: float, track_path: Path | None = None) -> Lyrics:
        """The timed lyrics. An untimed line sits evenly between its timed
        neighbours, or at `end_time` when no timed line follows it."""
        times = fill_gaps(self.times, end_time)
        return Lyrics(
            lines=tuple(
                replace(line, time_seconds=max(0.0, t))
                for line, t in zip(self.lines, times, strict=True)
            ),
            track_path=track_path,
        )

    def _remember(self) -> None:
        self._undo.append(list(self.times))
