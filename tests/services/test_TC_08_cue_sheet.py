"""TC-08-20..22 - Spec 08 CUE sheet, written beside the M3U playlist."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from album_builder.services import export
from album_builder.services.export import regenerate_album_exports


def _export(tmp_path: Path, tracks: list[tuple[str, str | None, str | None]],
            name: str = "My Album") -> tuple[Path, list[str]]:
    """Export an album of (file name, title, artist) songs. Returns its folder
    and the export warnings."""
    folder = tmp_path / "album"
    folder.mkdir(exist_ok=True)
    found = {}
    for file_name, title, artist in tracks:
        path = tmp_path / file_name
        path.write_bytes(b"X" * 128)
        found[path] = SimpleNamespace(
            path=path, title=title, artist=artist, album_artist=None,
            duration_seconds=30.0, is_missing=False,
        )
    album = SimpleNamespace(name=name, track_paths=[str(p) for p in found])
    library = SimpleNamespace(find=lambda path: found.get(Path(path)))
    _, warnings = regenerate_album_exports(album, library, folder)
    return folder, warnings


def test_cue_sheet_lists_the_numbered_files(tmp_path: Path) -> None:
    # Spec: TC-08-20
    folder, _ = _export(tmp_path, [
        ("a.mpeg", "Intro", "Band"), ("b.flac", 'The "Big" One', "Band"),
        ("c.aif", "Line\nbreak", "Band"),
    ])
    assert (folder / "playlist.cue").read_bytes().decode("utf-8") == """\
PERFORMER "Band"
TITLE "My Album"
FILE "01 - Intro.mp3" MP3
  TRACK 01 AUDIO
    TITLE "Intro"
    PERFORMER "Band"
    INDEX 01 00:00:00
FILE "02 - The _Big_ One.flac" WAVE
  TRACK 02 AUDIO
    TITLE "The 'Big' One"
    PERFORMER "Band"
    INDEX 01 00:00:00
FILE "03 - Linebreak.aif" AIFF
  TRACK 03 AUDIO
    TITLE "Line break"
    PERFORMER "Band"
    INDEX 01 00:00:00
"""


def test_cue_sheet_names_the_song_files_without_symlinks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Spec: TC-08-21. There are no numbered files to name on such a disk. Mixed
    # artists give no album artist, and an untagged song uses its file name.
    monkeypatch.setattr(export, "_supports_symlinks", lambda _folder: False)
    folder, _ = _export(tmp_path, [("a.mp3", None, None), ("b.mp3", "Two", "Band")])
    lines = (folder / "playlist.cue").read_text(encoding="utf-8").splitlines()
    assert lines[0] == 'TITLE "My Album"'
    assert f'FILE "{tmp_path / "a.mp3"}" MP3' in lines
    assert '    TITLE "a"' in lines and '    PERFORMER "Unknown Artist"' in lines


def test_no_cue_sheet_when_a_song_path_has_a_double_quote(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Spec: TC-08-21. The format cannot escape it, so the sheet would be broken.
    monkeypatch.setattr(export, "_supports_symlinks", lambda _folder: False)
    folder, warnings = _export(tmp_path, [('the "big" one.mp3', "Big", "Band")])
    assert not (folder / "playlist.cue").exists()
    assert any("double quote" in w for w in warnings)


def test_no_cue_sheet_when_the_format_cannot_hold_the_album(tmp_path: Path) -> None:
    # Spec: TC-08-22. A CUE sheet holds 1 to 99 songs. The old one must go, or it
    # would list songs the album no longer has.
    folder, _ = _export(tmp_path, [(f"{i}.mp3", f"S{i}", "Band") for i in range(99)])
    assert (folder / "playlist.cue").read_text(encoding="utf-8").count("  TRACK ") == 99
    folder, warnings = _export(tmp_path, [(f"{i}.mp3", f"S{i}", "Band") for i in range(100)])
    assert not (folder / "playlist.cue").exists()
    assert any("99" in w for w in warnings)
    _export(tmp_path, [("a.mp3", "A", "Band")])
    assert (folder / "playlist.cue").exists()
    folder, warnings = _export(tmp_path, [])
    assert not (folder / "playlist.cue").exists()
    assert warnings == []
