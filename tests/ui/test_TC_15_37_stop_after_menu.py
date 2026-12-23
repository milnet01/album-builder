"""Playback > Stop after this song - Spec 15 (MUSI-0420)."""

from __future__ import annotations


# Spec: TC-15-37
def test_menu_item_follows_the_controller(main_window) -> None:
    win = main_window
    action = win._stop_after_action
    playback = next(a.menu() for a in win.menuBar().actions() if a.text() == "Playback")
    assert playback.actions()[0] is action
    assert action.text() == "Stop after this song"
    assert action.isCheckable() and not action.isChecked()

    action.trigger()
    assert win._controller.stop_after_current() is True
    win._controller.set_stop_after_current(False)  # as when the song ends
    assert not action.isChecked()
