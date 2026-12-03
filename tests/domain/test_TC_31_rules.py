"""Spec 31 §4.2: smart-playlist rules, all/any matching, order and limit."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from album_builder.domain.play_history import SongStats
from album_builder.domain.smart_playlist import (
    Field,
    Op,
    Order,
    Rule,
    SmartPlaylist,
    matches,
    songs,
)
from album_builder.domain.track import Track

NOW = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)
NO_STATS = SongStats()


def _track(name: str = "a", **fields) -> Track:
    base = Track(
        path=Path(f"/music/{name}.mp3"),
        title=name,
        artist="Artist",
        album_artist="Artist",
        composer="",
        album="",
        comment="",
        lyrics_text=None,
        cover_data=None,
        cover_mime=None,
        duration_seconds=200.7,
        file_size_bytes=1,
        is_missing=False,
    )
    return replace(base, **fields)


JAZZ = _track("Blue", artist="JAZZ Trio", genre="Rock; Jazz", year=1985,
              modified=NOW - timedelta(days=30))
BARE = _track("Bare")  # no genre, no year, no file date
PLAYED = SongStats(plays=3, last_played=NOW - timedelta(days=2), favourited=NOW)

# (track, stats, field, op, value, expected)
CASES = [
    # Text: casefolded substring, equality and prefix.
    (JAZZ, NO_STATS, Field.ARTIST, Op.CONTAINS, "jazz", True),
    (JAZZ, NO_STATS, Field.ARTIST, Op.NOT_CONTAINS, "jazz", False),
    (JAZZ, NO_STATS, Field.ARTIST, Op.IS, "jazz trio", True),
    (JAZZ, NO_STATS, Field.ARTIST, Op.IS_NOT, "jazz trio", False),
    (JAZZ, NO_STATS, Field.ARTIST, Op.STARTS_WITH, "jaz", True),
    (JAZZ, NO_STATS, Field.ARTIST, Op.STARTS_WITH, "trio", False),
    (JAZZ, NO_STATS, Field.TITLE, Op.IS, "blue", True),
    (JAZZ, NO_STATS, Field.ALBUM_ARTIST, Op.IS, "artist", True),
    (BARE, NO_STATS, Field.ALBUM, Op.IS, "", True),
    (BARE, NO_STATS, Field.COMPOSER, Op.CONTAINS, "x", False),
    # Genre: one value at a time; a title holding the same text does not split.
    (JAZZ, NO_STATS, Field.GENRE, Op.IS, "Jazz", True),
    (JAZZ, NO_STATS, Field.GENRE, Op.IS_NOT, "Jazz", False),
    (JAZZ, NO_STATS, Field.GENRE, Op.STARTS_WITH, "ja", True),
    (JAZZ, NO_STATS, Field.GENRE, Op.NOT_CONTAINS, "rock", False),
    (JAZZ, NO_STATS, Field.GENRE, Op.IS, "Rock; Jazz", False),
    (_track("Rock; Jazz"), NO_STATS, Field.TITLE, Op.IS, "Jazz", False),
    (BARE, NO_STATS, Field.GENRE, Op.IS, "", True),
    (BARE, NO_STATS, Field.GENRE, Op.IS_NOT, "Jazz", True),
    # Numbers.
    (JAZZ, NO_STATS, Field.YEAR, Op.IS, 1985, True),
    (JAZZ, NO_STATS, Field.YEAR, Op.LT, 1990, True),
    (JAZZ, NO_STATS, Field.YEAR, Op.GT, 1990, False),
    (BARE, NO_STATS, Field.YEAR, Op.IS_NOT, 1990, True),
    (BARE, NO_STATS, Field.YEAR, Op.IS, 1990, False),
    (BARE, NO_STATS, Field.YEAR, Op.LT, 1990, False),
    (BARE, NO_STATS, Field.YEAR, Op.GT, 1990, False),
    (JAZZ, NO_STATS, Field.DURATION, Op.IS, 200, True),
    (JAZZ, NO_STATS, Field.PLAYS, Op.IS, 0, True),
    (JAZZ, PLAYED, Field.PLAYS, Op.GT, 2, True),
    # Dates: the day boundary is inclusive; no date matches only "not in".
    (JAZZ, NO_STATS, Field.DATE_ADDED, Op.IN_LAST_DAYS, 30, True),
    (JAZZ, NO_STATS, Field.DATE_ADDED, Op.IN_LAST_DAYS, 29, False),
    (JAZZ, NO_STATS, Field.DATE_ADDED, Op.NOT_IN_LAST_DAYS, 29, True),
    (BARE, NO_STATS, Field.DATE_ADDED, Op.IN_LAST_DAYS, 30, False),
    (BARE, NO_STATS, Field.DATE_ADDED, Op.NOT_IN_LAST_DAYS, 30, True),
    (JAZZ, NO_STATS, Field.LAST_PLAYED, Op.IN_LAST_DAYS, 30, False),
    (JAZZ, NO_STATS, Field.LAST_PLAYED, Op.NOT_IN_LAST_DAYS, 30, True),
    (JAZZ, PLAYED, Field.LAST_PLAYED, Op.IN_LAST_DAYS, 2, True),
    # Favourite.
    (JAZZ, PLAYED, Field.FAVOURITE, Op.IS, True, True),
    (JAZZ, NO_STATS, Field.FAVOURITE, Op.IS, True, False),
    (JAZZ, NO_STATS, Field.FAVOURITE, Op.IS, False, True),
]


@pytest.mark.parametrize(("track", "stats", "field", "op", "value", "expected"), CASES)
# Spec: TC-31-03
def test_matches(track, stats, field, op, value, expected) -> None:
    assert matches(Rule(field, op, value), track, stats, NOW) is expected


BY_TITLE = Order(Field.TITLE)


def _playlist(rules, *, match_all=True, order=BY_TITLE, limit=None):
    return SmartPlaylist("id", "name", match_all, tuple(rules), order, limit)


# Spec: TC-31-04
def test_match() -> None:
    a = _track("a", genre="Jazz")
    b = _track("b", year=1980)
    both = _track("c", genre="Jazz", year=1980)
    rules = [Rule(Field.GENRE, Op.IS, "jazz"), Rule(Field.YEAR, Op.IS, 1980)]
    pool = [(t, NO_STATS) for t in (a, b, both)]
    assert songs(_playlist(rules), pool, NOW) == [both]
    assert songs(_playlist(rules, match_all=False), pool, NOW) == [a, b, both]
    assert songs(_playlist([]), pool, NOW) == [a, b, both]
    assert songs(_playlist([], match_all=False), pool, NOW) == [a, b, both]


# Spec: TC-31-05
def test_order_limit() -> None:
    # By path a < b < c < d; by year descending d, c, then b (no year) last.
    a = _track("a", year=1990)
    b = _track("b")
    c = _track("c", year=2000)
    d = _track("d", year=2010)
    pool = [(t, NO_STATS) for t in (a, b, c, d)]
    by_year = Order(Field.YEAR, descending=True)
    assert songs(_playlist([], order=by_year), pool, NOW) == [d, c, a, b]
    assert songs(_playlist([], order=by_year, limit=2), pool, NOW) == [d, c]
    assert songs(_playlist([], order=Order(Field.YEAR)), pool, NOW) == [a, c, d, b]


# Spec: TC-31-05
def test_ties_break_by_title_then_path() -> None:
    x = replace(_track("x", year=2000), title="Same", path=Path("/music/2.mp3"))
    y = replace(_track("y", year=2000), title="Same", path=Path("/music/1.mp3"))
    z = _track("Alpha", year=2000)
    pool = [(t, NO_STATS) for t in (x, y, z)]
    for descending in (False, True):
        order = Order(Field.YEAR, descending=descending)
        assert songs(_playlist([], order=order), pool, NOW) == [z, y, x]
