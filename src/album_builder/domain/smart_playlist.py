"""Smart playlists: rules that pick songs from the library (Spec 31 §4.2).

Pure Python, no Qt. Rule values are only compared - casefolded substring,
equality and prefix tests, integer and date comparisons - never compiled or run
(Spec 31 §4.7).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from album_builder.domain.play_history import SongStats
from album_builder.domain.track import Track


class Field(StrEnum):
    # Each value is written to smart_playlists.json, and each text field's
    # value is also the `Track` attribute it reads (`getattr(track, value)`).
    TITLE = "title"
    ARTIST = "artist"
    ALBUM_ARTIST = "album_artist"
    ALBUM = "album"
    COMPOSER = "composer"
    GENRE = "genre"
    YEAR = "year"
    DURATION = "duration"
    PLAYS = "plays"
    DATE_ADDED = "date_added"
    LAST_PLAYED = "last_played"
    FAVOURITE = "favourite"


class Op(StrEnum):
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    IS = "is"
    IS_NOT = "is_not"
    STARTS_WITH = "starts_with"
    GT = "gt"
    LT = "lt"
    IN_LAST_DAYS = "in_last_days"
    NOT_IN_LAST_DAYS = "not_in_last_days"


TEXT_FIELDS = (Field.TITLE, Field.ARTIST, Field.ALBUM_ARTIST, Field.ALBUM,
               Field.COMPOSER, Field.GENRE)
NUMBER_FIELDS = (Field.YEAR, Field.DURATION, Field.PLAYS)
DATE_FIELDS = (Field.DATE_ADDED, Field.LAST_PLAYED)

TEXT_OPS = (Op.CONTAINS, Op.NOT_CONTAINS, Op.IS, Op.IS_NOT, Op.STARTS_WITH)
NUMBER_OPS = (Op.IS, Op.IS_NOT, Op.GT, Op.LT)
DATE_OPS = (Op.IN_LAST_DAYS, Op.NOT_IN_LAST_DAYS)

MAX_DAYS = 36500
# The largest whole number a rule may hold: a Qt spin box's ceiling, so the
# rule editor can always show a stored value. A larger one is unreadable.
MAX_NUMBER = 2**31 - 1
MAX_LIMIT = 9999


def ops_for(field: Field) -> tuple[Op, ...]:
    """The operators that fit `field` (Spec 31 §4.2 table)."""
    if field in TEXT_FIELDS:
        return TEXT_OPS
    if field in NUMBER_FIELDS:
        return NUMBER_OPS
    if field in DATE_FIELDS:
        return DATE_OPS
    return (Op.IS,)


@dataclass(frozen=True)
class Rule:
    field: Field
    op: Op
    value: str | int | bool


@dataclass(frozen=True)
class Order:
    by: Field  # any Field but FAVOURITE
    descending: bool = False


@dataclass(frozen=True)
class SmartPlaylist:
    id: str
    name: str
    match_all: bool
    rules: tuple[Rule, ...]
    order: Order
    limit: int | None  # 1..MAX_LIMIT, or None for no limit


@dataclass(frozen=True)
class UnreadableSmartPlaylist:
    """A stored entry this build cannot read (Spec 31 §4.3). Kept as its raw
    JSON value and written back unchanged; it matches no songs. `id` is a
    session-only handle, never written."""

    raw: object
    id: str

    @property
    def name(self) -> str:
        """The entry's stored name if it has a text one, else ""."""
        name = self.raw.get("name") if isinstance(self.raw, dict) else None
        return name if isinstance(name, str) else ""


def is_whole_number(value: object) -> bool:
    # bool is an int subclass; a bool is never a whole number here.
    return isinstance(value, int) and not isinstance(value, bool)


def rule_fits(rule: Rule) -> bool:
    """True when the rule's operator and value fit its field (§4.2, §4.3)."""
    if rule.op not in ops_for(rule.field):
        return False
    value = rule.value
    if rule.field in TEXT_FIELDS:
        return isinstance(value, str)
    if rule.field in NUMBER_FIELDS:
        return is_whole_number(value) and 0 <= value <= MAX_NUMBER
    if rule.field in DATE_FIELDS:
        return is_whole_number(value) and 1 <= value <= MAX_DAYS
    return isinstance(value, bool)


def _text_values(field: Field, track: Track) -> list[str]:
    """The casefolded text a text rule tests; genre one value at a time,
    split on the "; " that `track._join_genres` joins with."""
    if field is Field.GENRE:
        return [g.casefold() for g in track.genre.split("; ")] if track.genre else [""]
    return [getattr(track, field.value).casefold()]


def _number(field: Field, track: Track, stats: SongStats) -> int | None:
    if field is Field.YEAR:
        return track.year
    if field is Field.DURATION:
        return int(track.duration_seconds)
    return stats.plays


def _date(field: Field, track: Track, stats: SongStats) -> datetime | None:
    return track.modified if field is Field.DATE_ADDED else stats.last_played


def matches(rule: Rule, track: Track, stats: SongStats, now: datetime) -> bool:
    field, op, value = rule.field, rule.op, rule.value
    if field in TEXT_FIELDS:
        needle = str(value).casefold()
        values = _text_values(field, track)
        match op:
            case Op.CONTAINS:
                return any(needle in v for v in values)
            case Op.NOT_CONTAINS:
                return not any(needle in v for v in values)
            case Op.IS:
                return needle in values
            case Op.IS_NOT:
                return needle not in values
            case Op.STARTS_WITH:
                return any(v.startswith(needle) for v in values)
        return False
    if field in NUMBER_FIELDS:
        number = _number(field, track, stats)
        if number is None:
            return op is Op.IS_NOT  # a missing year matches only "is not"
        match op:
            case Op.IS:
                return number == value
            case Op.IS_NOT:
                return number != value
            case Op.GT:
                return number > value
            case Op.LT:
                return number < value
        return False
    if field in DATE_FIELDS:
        when = _date(field, track, stats)
        within = when is not None and when >= now - timedelta(days=int(value))
        return within if op is Op.IN_LAST_DAYS else not within
    return (stats.favourited is not None) == value


def _sort_value(field: Field, track: Track, stats: SongStats):
    """The value a song sorts by, or None when it has none (sorted last)."""
    if field in TEXT_FIELDS:
        return getattr(track, field.value).casefold() or None
    if field in NUMBER_FIELDS:
        return _number(field, track, stats)
    return _date(field, track, stats)


def songs(pl: SmartPlaylist, candidates: Iterable[tuple[Track, SongStats]],
          now: datetime) -> list[Track]:
    """The playlist's songs: matched, ordered, then cut to the limit (§4.2)."""
    test = all if pl.match_all else any
    # No rules matches everything, under "any" as well as "all".
    kept = [(t, s) for t, s in candidates
            if not pl.rules or test(matches(r, t, s, now) for r in pl.rules)]
    # Ties go by title then path, ascending in either direction: sort by the
    # tie-break first, then stably by the value (reverse= keeps stability).
    kept.sort(key=lambda ts: (ts[0].title.casefold(), str(ts[0].path)))
    present = [(t, v) for t, s in kept
               if (v := _sort_value(pl.order.by, t, s)) is not None]
    missing = [t for t, s in kept if _sort_value(pl.order.by, t, s) is None]
    present.sort(key=lambda tv: tv[1], reverse=pl.order.descending)
    ordered = [t for t, _ in present] + missing
    return ordered if pl.limit is None else ordered[:pl.limit]
