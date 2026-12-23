"""TC-20-18 - Quit with the window hidden still saves and stops (Spec 20)."""

from __future__ import annotations

from PyQt6.QtCore import QCoreApplication, QTimer
from PyQt6.QtWidgets import QApplication


def test_quit_with_the_window_hidden_saves(main_window, monkeypatch) -> None:
    # Spec: TC-20-18. Qt closes only the windows that show, so a window hidden
    # to the tray got no closeEvent.
    saved: list[bool] = []
    monkeypatch.setattr(main_window, "_save_state_now", lambda *_a: saved.append(True))
    main_window.show()
    main_window.hide()
    QTimer.singleShot(0, QApplication.quit)
    QCoreApplication.exec()
    assert saved
    before = len(saved)
    main_window._on_about_to_quit()  # already shut down: not a second time
    assert len(saved) == before
