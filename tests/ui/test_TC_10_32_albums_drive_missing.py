"""TC-10-32 - starting with the albums folder missing (Spec 10)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from album_builder import app


def test_nothing_is_asked_when_the_folder_is_there_or_not_set(tmp_path: Path, monkeypatch) -> None:
    # Spec: TC-10-32
    monkeypatch.setattr(app, "_ask_about_missing_albums", lambda _f: pytest.fail("asked"))
    assert app._albums_folder_ready(tmp_path) and app._albums_folder_ready(None)


def test_quitting_makes_no_folder(tmp_path: Path, monkeypatch) -> None:
    # Spec: TC-10-32. A second, empty library was once made here.
    folder = tmp_path / "drive" / "Albums"
    monkeypatch.setattr(app, "_ask_about_missing_albums", lambda _f: "quit")
    assert not app._albums_folder_ready(folder)
    assert not folder.parent.exists()


def test_try_again_carries_on_once_the_drive_is_back(tmp_path: Path, monkeypatch) -> None:
    # Spec: TC-10-32
    folder = tmp_path / "drive" / "Albums"
    asked: list[Path] = []

    def ask(missing: Path) -> str:
        asked.append(missing)
        if len(asked) == 2:
            folder.mkdir(parents=True)
        return "retry"

    monkeypatch.setattr(app, "_ask_about_missing_albums", ask)
    assert app._albums_folder_ready(folder)
    assert len(asked) == 2


def test_a_folder_that_cannot_be_made_is_told_and_asked_again(tmp_path: Path, monkeypatch) -> None:
    # Spec: TC-10-32
    (tmp_path / "drive").write_text("a file, so no folder can go here")
    answers = iter(["create", "quit"])
    told: list[str] = []
    monkeypatch.setattr(app, "_ask_about_missing_albums", lambda _f: next(answers))
    monkeypatch.setattr(app.QMessageBox, "warning", lambda _p, _t, text: told.append(text))
    assert not app._albums_folder_ready(tmp_path / "drive" / "Albums")
    assert len(told) == 1


@pytest.mark.parametrize(
    ("label", "answer"),
    [("Try again", "retry"), ("Start with an empty folder", "create"), ("Quit", "quit"),
     (None, "quit")],
)
def test_each_button_gives_its_answer(qtbot, tmp_path: Path, label, answer) -> None:
    # Spec: TC-10-32. None closes the box without choosing.
    def press() -> None:
        box = QApplication.activeModalWidget()
        if label is None:
            box.close()
        else:
            next(b for b in box.buttons() if b.text() == label).click()

    QTimer.singleShot(100, press)
    assert app._ask_about_missing_albums(tmp_path / "gone") == answer


def test_the_start_asks_before_it_opens_any_album(tmp_path: Path, monkeypatch) -> None:
    # Spec: TC-10-32
    lock = MagicMock()
    asked: list[Path | None] = []
    monkeypatch.setattr(app.sys, "argv", ["album-builder"])
    for name in ("QApplication", "setup_language", "resolve_app_icon"):
        monkeypatch.setattr(app, name, MagicMock())
    monkeypatch.setattr(app, "acquire_single_instance_lock", lambda: lock)
    monkeypatch.setattr(app.settings, "read_albums_folder", lambda: tmp_path / "gone")
    monkeypatch.setattr(app, "_albums_folder_ready", lambda f: bool(asked.append(f)))
    monkeypatch.setattr(app, "AlbumStore", lambda *_a: pytest.fail("opened"))
    assert app.run() == 0
    assert asked == [tmp_path / "gone"]
    lock.detach.assert_called_once()
