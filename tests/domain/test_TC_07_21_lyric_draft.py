"""Lyric times edited by hand - Spec 07 TC-07-21."""

from __future__ import annotations

import pytest

from album_builder.domain.lyric_draft import TimingDraft
from album_builder.domain.lyrics import LyricLine, Lyrics


def _timed(*times: float) -> TimingDraft:
    return TimingDraft.from_lyrics(
        Lyrics(lines=tuple(LyricLine(t, f"line {i}") for i, t in enumerate(times))))


# Spec: TC-07-21
def test_plain_lyrics_start_untimed_without_blank_lines() -> None:
    draft = TimingDraft.from_text("one\n\n  \ntwo\n")
    assert [line.text for line in draft.lines] == ["one", "two"]
    assert draft.times == [None, None]
    assert not draft.any_timed
    assert not draft.changed


# Spec: TC-07-21
def test_a_tap_keeps_the_lines_in_order() -> None:
    draft = _timed(1.0, 9.0, 12.0, 30.0)
    draft.tap(2, 5.0)
    assert draft.times == [1.0, 5.0, 5.0, 30.0]
    draft.tap(1, 20.0)
    assert draft.times == [1.0, 20.0, 20.0, 30.0]


# Spec: TC-07-21
def test_shifting_past_the_start_and_back_loses_nothing() -> None:
    draft = _timed(0.0, 0.3, 4.0)
    draft.shift(-0.5)
    assert [ln.time_seconds for ln in draft.result(end_time=60).lines] == [0.0, 0.0, 3.5]
    draft.shift(0.5)
    assert [ln.time_seconds for ln in draft.result(end_time=60).lines] == pytest.approx(
        [0.0, 0.3, 4.0])


# Spec: TC-07-21
def test_undo_takes_back_one_step_at_a_time() -> None:
    draft = _timed(1.0, 2.0)
    draft.tap(0, 1.5)
    draft.shift(1.0)
    draft.undo()
    assert draft.times == [1.5, 2.0]
    assert draft.changed
    draft.undo()
    draft.undo()  # nothing left: harmless
    assert draft.times == [1.0, 2.0]
    assert not draft.changed


# Spec: TC-07-21
def test_untimed_lines_are_spread_and_trailing_ones_go_to_the_end() -> None:
    draft = TimingDraft.from_text("a\nb\nc\nd")
    draft.tap(0, 10.0)
    draft.tap(2, 20.0)
    result = draft.result(end_time=90.0)
    assert [ln.time_seconds for ln in result.lines] == [10.0, 15.0, 20.0, 90.0]
    assert [ln.text for ln in result.lines] == ["a", "b", "c", "d"]
