"""TC-10-31 - a copied or damaged album folder is named, never swapped in (Spec 10)."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

import pytest

from album_builder.persistence import album_io
from album_builder.services.album_store import AlbumStore


@pytest.mark.parametrize("copy_name", ["summer-mix (1)", "backup of summer-mix", "mix bak"])
def test_a_backup_copy_does_not_replace_the_album(qtbot, tmp_path: Path, copy_name: str) -> None:
    # Spec: TC-10-31. Later edits once went into the backup.
    album = AlbumStore(tmp_path).create(name="Summer Mix", target_count=3)
    shutil.copytree(tmp_path / "summer-mix", tmp_path / copy_name)
    before = (tmp_path / copy_name / "album.json").read_bytes()
    store = AlbumStore(tmp_path)
    assert (tmp_path / copy_name / "album.json").read_bytes() == before
    assert store.folder_for(album.id) == tmp_path / "summer-mix"
    assert len(store.list()) == 1 and store.not_opened == (copy_name,)


def test_a_damaged_album_is_named_and_another_folder_is_not(qtbot, tmp_path: Path) -> None:
    # Spec: TC-10-31
    (tmp_path / "broken").mkdir()
    (tmp_path / "broken" / "album.json").write_text("{", encoding="utf-8")
    (tmp_path / "holiday photos").mkdir()
    assert AlbumStore(tmp_path).not_opened == ("broken",)


def test_a_repair_that_cannot_be_saved_still_opens_the_album(
    qtbot, tmp_path: Path, monkeypatch
) -> None:
    # Spec: TC-10-31. A read-only drive once hid a healthy album.
    album = AlbumStore(tmp_path).create(name="Mix", target_count=3)
    (tmp_path / "mix").rename(tmp_path / "new-name")

    def read_only(*_args, **_kwargs):
        raise OSError("Read-only file system")

    monkeypatch.setattr(album_io, "save_album", read_only)
    store = AlbumStore(tmp_path)
    assert store.get(album.id) is not None and store.not_opened == ()


def test_a_renamed_album_wins_over_an_older_copy_with_a_shorter_name(
    qtbot, tmp_path: Path
) -> None:
    # Spec: TC-10-31. Both folders are named after the album they hold.
    first = AlbumStore(tmp_path)
    album = first.create(name="Mix", target_count=3)
    shutil.copytree(tmp_path / "mix", tmp_path / "mix (1)")
    time.sleep(0.01)  # updated_at is kept to the millisecond
    first.rename(album.id, "Songs for the long road")
    store = AlbumStore(tmp_path)
    assert store.get(album.id).name == "Songs for the long road"
    assert store.not_opened == ("mix (1)",)
