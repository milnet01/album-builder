"""TC-01-29 - an odd or damaged song file never stops the app (Spec 01)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from album_builder.domain import track as module
from album_builder.domain.track import Track


@pytest.mark.parametrize("text", ["99999 dB", "nan", "inf", "-1e400 dB"])
def test_a_wild_loudness_value_is_ignored(text: str) -> None:
    # Spec: TC-01-29. Applying it overflowed and closed the app.
    assert module._parse_gain_db([text]) is None
    assert module._parse_gain_db(["-6.48 dB"]) == -6.48


def test_a_picture_stored_as_text_is_ignored() -> None:
    # Spec: TC-01-29
    assert module._parse_asf_picture("text") is None


def test_a_file_date_the_system_refuses_is_left_out(tracks_dir: Path, monkeypatch) -> None:
    # Spec: TC-01-29. Windows refuses a date before 1970.
    from datetime import datetime

    class Windows(datetime):
        @classmethod
        def fromtimestamp(cls, stamp, tz=None):
            if stamp < 0:
                raise OSError(22, "Invalid argument")
            return super().fromtimestamp(stamp, tz)

    monkeypatch.setattr(module, "datetime", Windows)
    song = next(tracks_dir.glob("*.mp3"))
    os.utime(song, (-10, -10))
    assert Track.from_path(song).modified is None
