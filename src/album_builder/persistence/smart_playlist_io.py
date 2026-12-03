"""Smart playlists <-> .album-builder/smart_playlists.json (Spec 31 §4.3).

User data, like playlists.json: `load_smart_playlists` RAISES on a file it
cannot read as a whole, or one written by a newer app. An entry that breaks
any constraint is kept as an `UnreadableSmartPlaylist` and written back
unchanged - never dropped, never partly kept, so "match all" cannot widen.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable, Iterable
from pathlib import Path

from album_builder.domain.smart_playlist import (
    MAX_LIMIT,
    Field,
    Op,
    Order,
    Rule,
    SmartPlaylist,
    UnreadableSmartPlaylist,
    is_whole_number,
    rule_fits,
)
from album_builder.persistence.atomic_io import atomic_write_text
from album_builder.persistence.schema import UnreadableSchemaError, migrate_forward
from album_builder.persistence.state_io import STATE_DIR

CURRENT_SCHEMA_VERSION = 1
SMART_FILE = "smart_playlists.json"

# Empty until a v2 schema lands.
MIGRATIONS: dict[int, Callable[[dict], dict]] = {}

_ENTRY_KEYS = {"id", "name", "match", "rules", "order", "limit"}
_RULE_KEYS = {"field", "op", "value"}
_ORDER_KEYS = {"by", "descending"}

AnySmart = SmartPlaylist | UnreadableSmartPlaylist


def smart_playlists_path(project_root: Path) -> Path:
    return project_root / STATE_DIR / SMART_FILE


def _parse_rule(raw: object) -> Rule | None:
    if not isinstance(raw, dict) or set(raw) != _RULE_KEYS:
        return None
    try:
        rule = Rule(Field(raw["field"]), Op(raw["op"]), raw["value"])
    except ValueError:
        return None
    return rule if rule_fits(rule) else None


def _parse_order(raw: object) -> Order | None:
    if not isinstance(raw, dict) or set(raw) != _ORDER_KEYS:
        return None
    if not isinstance(raw["descending"], bool):
        return None
    try:
        by = Field(raw["by"])
    except ValueError:
        return None
    return None if by is Field.FAVOURITE else Order(by, raw["descending"])


def _parse(raw: object, seen_ids: set[str]) -> SmartPlaylist | None:
    """The entry as a `SmartPlaylist`, or None if any constraint fails."""
    if not isinstance(raw, dict) or set(raw) != _ENTRY_KEYS:
        return None
    pl_id, name, match, limit = raw["id"], raw["name"], raw["match"], raw["limit"]
    if not isinstance(pl_id, str) or not pl_id or pl_id in seen_ids:
        return None
    if not isinstance(name, str) or not name.strip():
        return None
    if match not in ("all", "any"):
        return None
    if limit is not None and not (is_whole_number(limit) and 1 <= limit <= MAX_LIMIT):
        return None
    if not isinstance(raw["rules"], list):
        return None
    rules = [_parse_rule(r) for r in raw["rules"]]
    order = _parse_order(raw["order"])
    if order is None or None in rules:
        return None
    return SmartPlaylist(pl_id, name, match == "all", tuple(rules), order, limit)


def load_smart_playlists(project_root: Path) -> list[AnySmart] | None:
    """Load the smart playlists, or None when the file is absent.

    Raises `UnreadableSchemaError` on bytes that are not UTF-8, a non-object
    top level, a missing or non-int `schema_version`, or a non-array
    `smart_playlists`; `json.JSONDecodeError` on non-JSON; `SchemaTooNewError`
    on a newer version; `OSError` if the file cannot be read.
    """
    path = smart_playlists_path(project_root)
    if not path.exists():
        return None
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise UnreadableSchemaError(f"{SMART_FILE} is not UTF-8: {exc}") from exc
    data = migrate_forward(
        json.loads(text), current=CURRENT_SCHEMA_VERSION, migrations=MIGRATIONS,
    )
    entries = data.get("smart_playlists")
    if not isinstance(entries, list):
        raise UnreadableSchemaError(f"{SMART_FILE}: 'smart_playlists' is missing or not an array")
    loaded: list[AnySmart] = []
    seen_ids: set[str] = set()
    for raw in entries:
        parsed = _parse(raw, seen_ids)
        if parsed is None:
            loaded.append(UnreadableSmartPlaylist(raw, uuid.uuid4().hex))
        else:
            seen_ids.add(parsed.id)
            loaded.append(parsed)
    return loaded


def _to_json(pl: AnySmart) -> object:
    if isinstance(pl, UnreadableSmartPlaylist):
        return pl.raw
    return {
        "id": pl.id,
        "limit": pl.limit,
        "match": "all" if pl.match_all else "any",
        "name": pl.name,
        "order": {"by": pl.order.by.value, "descending": pl.order.descending},
        "rules": [
            {"field": r.field.value, "op": r.op.value, "value": r.value} for r in pl.rules
        ],
    }


def save_smart_playlists(project_root: Path, playlists: Iterable[AnySmart]) -> None:
    """Atomically write every entry in order, creating `.album-builder/` if needed."""
    path = smart_playlists_path(project_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": CURRENT_SCHEMA_VERSION,
        "smart_playlists": [_to_json(pl) for pl in playlists],
    }
    atomic_write_text(path, json.dumps(payload, indent=2, sort_keys=True))
