"""Spec 31 §4.3: smart_playlists.json round trip, and unreadable entries kept."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from album_builder.domain.smart_playlist import (
    Field,
    Op,
    Order,
    Rule,
    SmartPlaylist,
    UnreadableSmartPlaylist,
)
from album_builder.persistence.schema import UnreadableSchemaError
from album_builder.persistence.smart_playlist_io import (
    load_smart_playlists,
    save_smart_playlists,
    smart_playlists_path,
)

RECENT = SmartPlaylist(
    id="aa11", name="Recently added", match_all=True,
    rules=(Rule(Field.DATE_ADDED, Op.IN_LAST_DAYS, 30),),
    order=Order(Field.DATE_ADDED, descending=True), limit=None,
)
MIXED = SmartPlaylist(
    id="bb22", name="Old jazz", match_all=False,
    rules=(Rule(Field.GENRE, Op.IS, "Jazz"), Rule(Field.YEAR, Op.LT, 1990),
           Rule(Field.FAVOURITE, Op.IS, True), Rule(Field.TITLE, Op.CONTAINS, "")),
    order=Order(Field.TITLE), limit=25,
)


# Spec: TC-31-06
def test_round_trip(tmp_path: Path) -> None:
    save_smart_playlists(tmp_path, [RECENT, MIXED])
    assert load_smart_playlists(tmp_path) == [RECENT, MIXED]
    text = smart_playlists_path(tmp_path).read_text()
    data = json.loads(text)
    assert text == json.dumps(data, indent=2, sort_keys=True)
    assert data["schema_version"] == 1


# Spec: TC-31-06
def test_absent_file_loads_as_none(tmp_path: Path) -> None:
    assert load_smart_playlists(tmp_path) is None


def _valid() -> dict:
    return {
        "id": "cc33", "name": "Good", "match": "all", "limit": None,
        "order": {"by": "title", "descending": False},
        "rules": [{"field": "plays", "op": "is", "value": 0}],
    }


def _rule(**over) -> dict:
    entry = _valid()
    entry["rules"] = [{"field": "plays", "op": "is", "value": 0, **over}]
    return entry


def _with(**over) -> dict:
    return {**_valid(), **over}


def _without(key: str) -> dict:
    entry = _valid()
    del entry[key]
    return entry


BAD = {
    "unknown key": _with(colour="red"),
    "unknown field": _rule(field="mood"),
    "unknown op": _rule(op="like"),
    "op does not fit field": _rule(op="contains"),
    "value wrong type": _rule(value="0"),
    "negative number": _rule(value=-1),
    "number past the editor's range": _rule(value=2**31),
    "bool as number": _rule(value=True),
    "days out of range": _rule(field="date_added", op="in_last_days", value=0),
    "bool limit": _with(limit=True),
    "limit out of range": _with(limit=10000),
    "missing id": _without("id"),
    "empty name": _with(name="  "),
    "bad match": _with(match="some"),
    "order by favourite": _with(order={"by": "favourite", "descending": False}),
    "rule unknown key": _rule(note="x"),
    "not an object": ["a list"],
}


@pytest.mark.parametrize("bad", BAD.values(), ids=BAD.keys())
# Spec: TC-31-07
def test_unreadable_kept(tmp_path: Path, bad) -> None:
    path = smart_playlists_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"schema_version": 1, "smart_playlists": [bad, _valid()]}))

    loaded = load_smart_playlists(tmp_path)
    assert isinstance(loaded[0], UnreadableSmartPlaylist)
    assert loaded[0].raw == bad
    good = loaded[1]
    assert isinstance(good, SmartPlaylist)

    save_smart_playlists(tmp_path, [loaded[0], replace(good, name="Edited")])
    written = json.loads(path.read_text())["smart_playlists"]
    assert written[0] == bad
    assert written[1]["name"] == "Edited"


# Spec: TC-31-07
def test_duplicate_id_is_unreadable(tmp_path: Path) -> None:
    path = smart_playlists_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"schema_version": 1, "smart_playlists": [_valid(), _valid()]}))
    loaded = load_smart_playlists(tmp_path)
    assert isinstance(loaded[0], SmartPlaylist)
    assert isinstance(loaded[1], UnreadableSmartPlaylist)
    assert loaded[0].id != loaded[1].id


@pytest.mark.parametrize("text", [
    "not json", "[]", '{"smart_playlists": []}',
    '{"schema_version": 1, "smart_playlists": {}}',
])
# Spec: TC-31-08
def test_unreadable_file_raises(tmp_path: Path, text: str) -> None:
    path = smart_playlists_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text(text)
    with pytest.raises((ValueError, UnreadableSchemaError)):
        load_smart_playlists(tmp_path)
