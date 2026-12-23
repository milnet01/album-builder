"""TC-10-29 - a settings.json someone broke by hand is kept (Spec 10)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from album_builder.persistence import settings


@pytest.fixture
def path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    target = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: target)
    return target


@pytest.mark.parametrize("data", [
    b'{"tracks_folder": "D:\\Music"}',  # one backslash: not JSON
    b'{"tracks_folder": "/m/Jos\xe9"}',  # not UTF-8
    b"[]",
])
def test_an_unreadable_file_is_backed_up_before_saving(path: Path, data: bytes) -> None:
    # Spec: TC-10-29
    path.write_bytes(data)
    settings.write_audio(settings.read_audio())
    assert path.with_name("settings.json.corrupt.bak").read_bytes() == data
    assert "audio" in json.loads(path.read_text(encoding="utf-8"))


def test_a_byte_order_mark_is_fine(path: Path, tmp_path: Path) -> None:
    # Spec: TC-10-29. Windows Notepad can add one.
    path.write_bytes(b"\xef\xbb\xbf" + json.dumps({"tracks_folder": str(tmp_path)}).encode())
    assert settings.read_tracks_folder() == tmp_path
    settings.write_audio(settings.read_audio())
    assert settings.read_tracks_folder() == tmp_path
    assert not path.with_name("settings.json.corrupt.bak").exists()


def test_a_file_that_cannot_be_read_now_is_left_alone(path: Path, monkeypatch) -> None:
    # Spec: TC-10-29
    path.write_text('{"tracks_folder": "/m"}', encoding="utf-8")
    real = Path.read_bytes

    def locked(self: Path) -> bytes:
        if self == path:
            raise PermissionError("locked")
        return real(self)

    audio = settings.read_audio()
    monkeypatch.setattr(Path, "read_bytes", locked)
    settings.write_audio(audio)
    monkeypatch.undo()
    assert path.read_text(encoding="utf-8") == '{"tracks_folder": "/m"}'


def test_a_newer_file_with_a_byte_order_mark_is_not_saved_over(path: Path) -> None:
    # Spec: TC-10-27
    data = b'\xef\xbb\xbf{"schema_version": 99}'
    path.write_bytes(data)
    settings.write_audio(settings.read_audio())
    assert path.read_bytes() == data
