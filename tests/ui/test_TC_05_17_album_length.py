"""The album's total length and what it fits on - Spec 05 TC-05-17."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QMessageBox

from album_builder.domain.album import Album
from album_builder.ui.album_order_pane import AlbumOrderPane, length_report


@pytest.fixture
def shown(qtbot, main_window, monkeypatch):
    """A pane, a way to fill it with songs of given lengths, and what its
    message boxes said."""
    pane = AlbumOrderPane()
    qtbot.addWidget(pane)
    sample = next(iter(main_window._library_watcher.library().tracks))
    messages: list[str] = []
    monkeypatch.setattr(QMessageBox, "information", lambda _p, _t, text: messages.append(text))

    def fill(*lengths: float) -> Album:
        tracks = [replace(sample, path=Path(f"/abs/{i}.mp3"), duration_seconds=s)
                  for i, s in enumerate(lengths)]
        album = Album.create(name="x", target_count=max(1, len(tracks)))
        album.track_paths = [t.path for t in tracks]
        pane.set_album(album, tracks)
        return album

    return pane, fill, messages


# Spec: TC-05-17
def test_the_total_shows_only_for_an_album_with_songs(shown) -> None:
    pane, fill, _ = shown
    assert not pane.length_button.isVisibleTo(pane)
    fill(60.0, 75.0)
    assert pane.length_button.isVisibleTo(pane)
    assert pane.length_button.text() == "Total length: 2:15"
    fill()
    assert not pane.length_button.isVisibleTo(pane)
    pane.set_album(None, [])
    assert not pane.length_button.isVisibleTo(pane)


# Spec: TC-05-17
def test_too_long_for_a_cd_shows_without_a_click(shown) -> None:
    pane, fill, _ = shown
    fill(79 * 60 + 57)
    assert "too long" not in pane.length_button.text()
    fill(79 * 60 + 58)
    assert "too long for a CD" in pane.length_button.text()


# Spec: TC-05-17
def test_the_report_follows_the_order_after_a_move(shown) -> None:
    pane, fill, messages = shown
    fill(600.0, 100.0, 100.0, 100.0)
    pane.length_button.click()
    assert "songs 1 to 1 on side A (10:00) and songs 2 to 4 on side B (5:00)" in messages[-1]
    pane.reorder(0, 3)
    pane.length_button.click()
    assert "songs 1 to 3 on side A (5:00) and songs 4 to 4 on side B (10:00)" in messages[-1]


# Spec: TC-05-17
@pytest.mark.parametrize("lengths, says, silent", [
    ([1200, 1200], ["CD: fits.", "within the usual 22:00"], ["too long", "not known"]),
    ([1320, 1320], ["within the usual 22:00"], ["too long"]),
    ([1321, 1320], ["CD: fits.", "too long for one 12-inch record"], ["within"]),
    ([2400, 2300], ["CD: only just fits", "1:18:00"], ["CD: fits."]),
    ([2400, 2460], ["CD: too long by 1:03", "1:19:57"], ["CD: fits."]),
    ([100, 0], ["more than 1:40", "Songs whose length is not known: 1."],
     ["fits", "within", "side B"]),
    ([4800, 0], ["CD: too long by 0:03"], ["side A"]),
    ([100], ["everything goes on side A (1:40)"], ["side B"]),
])
def test_what_the_report_says(lengths, says, silent) -> None:
    text = length_report(lengths)
    for part in says:
        assert part in text
    for part in silent:
        assert part not in text


# Spec: TC-05-17
def test_a_song_missing_from_the_library_counts_as_unknown(shown) -> None:
    pane, fill, messages = shown
    album = fill(60.0)
    album.track_paths.append(Path("/abs/gone.mp3"))
    pane.length_button.click()
    assert "not known: 1." in messages[-1]


# Spec: TC-05-17
def test_adding_and_losing_a_song_updates_the_total(main_window) -> None:
    button = main_window.album_order_pane.length_button
    album = main_window._store.create(name="Mine", target_count=3)
    main_window.top_bar.switcher.set_current(album.id)
    assert button.isHidden()
    song = next(iter(main_window._library_watcher.library().tracks))
    main_window._on_selection_toggled(song.path, True)
    assert not button.isHidden()
    assert button.text().startswith("Total length: 0:01")
    song.path.unlink()
    main_window._library_watcher.refresh()
    assert button.text() == "Total length: more than 0:00"


# Spec: TC-05-17 - whole seconds per song, as the album report counts them.
def test_the_parts_add_up_to_the_total(shown) -> None:
    pane, fill, messages = shown
    fill(600.4, 600.4)
    assert pane.length_button.text() == "Total length: 20:00"
    pane.length_button.click()
    assert messages[-1].count("(10:00)") == 2
    fill(4797.3)
    assert "too long" not in pane.length_button.text()
