"""Album export pipeline (Spec 08).

Generates the live `playlist.m3u8`, `playlist.cue` and numbered symlink folder
for each album on every mutation. Transactional via a `.export.new/` staging dir; the live
folder converges to canonical state via the drift-detection invariant
checked from `AlbumStore.rescan()` even after a kill mid-`_commit_export`.

Public API:
- `sanitise_title(text)` -> canonical filename helper used by Spec 09 too.
- `regenerate_album_exports(album, library, folder, *, strict=False)` -
  drives the staging-folder transactional sequence.
- `is_export_fresh(album, folder, library)` -> bool. Drift detection:
  live symlink count vs. expected non-missing track count. False means
  the caller should schedule a regeneration on next mutation.
- `cleanup_stale_staging(folder)` -> bool. Wipes `.export.new/` from a
  prior crash; returns True when something was actually wiped.

Non-symlink filesystems (FAT/exFAT, Windows without Developer Mode) are
handled playlist-only (Spec 22): `_supports_symlinks` probes the target dir,
and when it returns False the export writes `playlist.m3u8`, `playlist.cue` + album artifacts
with no numbered entries -- no hardlink, copy, consent dialog, or capability
cache. On Linux the probe always returns True, so the export is unchanged.
"""

from __future__ import annotations

import logging
import os
import shutil
import uuid
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

STAGING_DIRNAME = ".export.new"
EXPORT_LOG_FILENAME = ".export-log"
PLAYLIST_FILENAME = "playlist.m3u8"
CUE_FILENAME = "playlist.cue"
CUE_MAX_TRACKS = 99  # the format numbers its tracks 01 to 99
EXPORT_LOG_RETAIN = 10
SANITISE_MAX_CODEPOINTS = 100
SANITISE_MAX_BYTES = 240
_FORBIDDEN_FILENAME_CHARS = set('/\\:*?"<>|')
_PATH_REJECT_CTRL = {"\n", "\r", "\t"}
# Sanity-check threshold: each newly-staged symlink must read at least this
# many bytes from its target without raising. Zero-byte returns indicate a
# truncated source file; logged-but-not-aborted per Spec 08 §Disk-read checks.
_SYMLINK_SANITY_MIN_BYTES = 1


class ExportFailed(Exception):
    """Raised when the export pipeline cannot start (permissions, disk
    full, invalid staging path) or when `_commit_export(strict=True)`
    detects a partial promote. Caller surfaces as a user-friendly toast."""


def sanitise_title(text: str) -> str:
    """Canonical filename sanitiser (Spec 08 §Symlink filenames + Spec 09 §File naming).

    Pipeline:
      1. Replace forbidden characters (/ \\ : * ? " < > |) with `_`.
      2. Strip ASCII control characters (`\\x00`-`\\x1f`, `\\x7f`).
      3. Repeat-trim leading/trailing whitespace and dots until stable.
      4. Truncate to 100 Unicode codepoints, then trim further if UTF-8
         byte length exceeds 240 (ext4 NAME_MAX=255 minus headroom for
         prefix + extension).
      5. Empty after the above → return "" (callers fall back to a
         positional `track-{NN}` form when this matters).
    """
    out = "".join(("_" if c in _FORBIDDEN_FILENAME_CHARS else c) for c in text)
    out = "".join(c for c in out if not (ord(c) < 0x20 or ord(c) == 0x7F))
    # Repeat-until-stable trim of whitespace + dots : `. foo .``. foo .` should
    # collapse to `foo`.
    while True:
        stripped = out.strip().strip(".")
        if stripped == out:
            break
        out = stripped
    if len(out) > SANITISE_MAX_CODEPOINTS:
        out = out[:SANITISE_MAX_CODEPOINTS]
    while len(out.encode("utf-8")) > SANITISE_MAX_BYTES and out:
        out = out[:-1]
    return out


def _track_artist(track: Any) -> str | None:
    """Extract a single-best-guess artist from a Track-like with mutagen tags.

    Looks at `track.artist` (TPE1) first, then `track.album_artist` (TPE2).
    Returns None if neither is present. The Track type is not pinned here
    because the export pipeline is `library`-driven and accepts any object
    with `artist` / `album_artist` attributes (duck-typed for testability).
    """
    artist = getattr(track, "artist", None)
    if artist:
        return artist
    album_artist = getattr(track, "album_artist", None)
    return album_artist or None


def _shared_artist(tracks: list[Any]) -> str | None:
    """The artist every track has, or None when they differ or lack one."""
    artists = {_track_artist(track) for track in tracks}
    return artists.pop() if len(artists) == 1 else None


def _track_title(track: Any, fallback_path: Path) -> str:
    """Track title with mutagen-empty fallback to file stem (Spec 08 §Errors)."""
    title = getattr(track, "title", None)
    if title:
        return title
    return fallback_path.stem


def _track_duration_seconds(track: Any) -> int:
    """Integer seconds for `#EXTINF`; 0 when mutagen returns None (Spec 08 §Outputs)."""
    seconds = getattr(track, "duration_seconds", None)
    if seconds is None:
        return 0
    return round(float(seconds))


def _ext_for_symlink(source_suffix: str) -> str:
    """Spec 08 §Symlink filenames extension rule.

    `.mpeg` rewrites to `.mp3` (firmware-level players accept `.mp3` more
    reliably than `.mpeg` despite identical bytes). Everything else passes
    through lower-cased.
    """
    s = source_suffix.lower()
    return ".mp3" if s == ".mpeg" else s


def _dedup_title(title: str, used_titles: set[str]) -> str:
    """Suffix `(2)`, `(3)`, ... when the sanitised title collides with an
    earlier track in the album.

    Spec 08 §Robustness collision rule : `. foo .``track A.mp3` + `track A!.mp3`
    both sanitise to `track A`; the second becomes `track A (2)`. The
    track-number prefix is added by the caller after this function
    returns, so this dedup operates on the title alone.
    """
    if title not in used_titles:
        used_titles.add(title)
        return title
    i = 2
    while True:
        candidate = f"{title} ({i})"
        if candidate not in used_titles:
            used_titles.add(candidate)
            return candidate
        i += 1


def _cannot_be_listed(path: Path) -> bool:
    """True for a path with a line break or tab, or one that is not real text
    (an old Linux file name in another encoding)."""
    s = str(path)
    try:
        s.encode("utf-8")
    except UnicodeEncodeError:
        return True
    return any(c in _PATH_REJECT_CTRL for c in s)


def _render_m3u(album: Any, library: Any) -> str:
    """Render the M3U body (Spec 08 §Outputs).

    Empty album → single-line `#EXTM3U\\n`. Otherwise a `#PLAYLIST:` line
    plus a `#EXTART:` line iff every selected track shares an artist.
    `#EXTINF:<dur>,<artist> - <title>` + absolute path per track. Missing
    tracks (None from `library.find` or `is_missing=True`) are omitted in
    non-strict mode; the absent index is silently skipped (the symlink
    pass omits the same entry).
    """
    lines: list[str] = ["#EXTM3U"]
    if not album.track_paths:
        return "#EXTM3U\n"

    # Collect tracks for the iteration and the shared-artist predicate.
    rendered: list[tuple[Path, Any]] = []
    for track_path_str in album.track_paths:
        track_path = Path(track_path_str)
        track = library.find(track_path)
        if track is None or getattr(track, "is_missing", False):
            continue
        if _cannot_be_listed(track_path):
            logger.warning("skipping track whose path a playlist cannot hold: %r", track_path)
            continue
        rendered.append((track_path, track))

    if not rendered:
        return "#EXTM3U\n"

    name = getattr(album, "name", "") or ""
    if name:
        lines.append(f"#PLAYLIST:{name}")

    shared_artist = _shared_artist([track for _, track in rendered])
    if shared_artist:
        lines.append(f"#EXTART:{shared_artist}")

    for track_path, track in rendered:
        artist = _track_artist(track) or "Unknown Artist"
        title = _track_title(track, track_path)
        duration = _track_duration_seconds(track)
        lines.append("")  # blank separator
        lines.append(f"#EXTINF:{duration},{artist} - {title}")
        lines.append(str(track_path))
    return "\n".join(lines) + "\n"


def _cue_text(text: str) -> str:
    """`text` as a quoted CUE string. The format has no escape for a double
    quote and is read line by line, so both are replaced."""
    return '"' + " ".join(text.split()).replace('"', "'") + '"'


def _cue_file_type(suffix: str) -> str:
    """The format's own word for a song's file type. By custom, players read
    WAVE as "any other audio file"."""
    match _ext_for_symlink(suffix):
        case ".mp3":
            return "MP3"
        case ".aif" | ".aiff":
            return "AIFF"
        case _:
            return "WAVE"


def _render_cue(album: Any, entries: list[tuple[str, Path, Any]]) -> str:
    """Render the CUE sheet (Spec 08 Outputs) from (file to name, source path,
    track) entries in album order: one file per song, each starting at 0."""
    shared_artist = _shared_artist([track for _, _, track in entries])
    lines = [f"PERFORMER {_cue_text(shared_artist)}"] if shared_artist else []
    lines.append(f"TITLE {_cue_text(album.name)}")
    for number, (file_name, track_path, track) in enumerate(entries, start=1):
        lines += [
            f'FILE "{file_name}" {_cue_file_type(track_path.suffix)}',
            f"  TRACK {number:02d} AUDIO",
            f"    TITLE {_cue_text(_track_title(track, track_path))}",
            f"    PERFORMER {_cue_text(_track_artist(track) or 'Unknown Artist')}",
            "    INDEX 01 00:00:00",
        ]
    return "\n".join(lines) + "\n"


def _supports_symlinks(directory: Path) -> bool:
    """Return True iff `directory`'s filesystem supports symlinks (Spec 22).

    Creates and immediately unlinks a uniquely-named throwaway symlink inside
    `directory`; returns False on OSError (FAT/exFAT, Windows without Developer
    Mode). A couple of syscalls, no persistence. On Linux this always returns
    True, so the export path is unchanged.
    """
    probe = directory / f".symlink-probe-{uuid.uuid4().hex}"
    try:
        probe.symlink_to(".")
    except OSError:
        return False
    try:
        probe.unlink()
    except OSError:
        pass
    return True


def is_export_fresh(album: Any, folder: Path, library: Any) -> bool:
    """Drift-detection invariant (Spec 08 §`_commit_export` Drift-detection).

    Returns True iff the live folder's symlink count equals the count of
    non-missing tracks in `album.track_paths`. A False return tells
    `AlbumStore.load()` (or any caller) to schedule a regeneration on the
    next mutation. Live `playlist.m3u8` is checked separately by callers.
    """
    if not folder.exists():
        return False
    expected = 0
    for track_path_str in album.track_paths:
        track_path = Path(track_path_str)
        track = library.find(track_path)
        if track is None or getattr(track, "is_missing", False):
            continue
        if _cannot_be_listed(track_path):
            continue
        expected += 1
    if not _supports_symlinks(folder):
        # Playlist-only export creates zero symlinks by design (Spec 22 INV-22-3);
        # expect zero so it never reads as perpetually stale.
        expected = 0
    actual = sum(1 for p in folder.iterdir() if p.is_symlink())
    return actual == expected


def _wipe_staging(staging: Path) -> None:
    if staging.exists():
        shutil.rmtree(staging, ignore_errors=True)


def _build_staging(
    album: Any,
    library: Any,
    staging: Path,
    *,
    strict: bool,
    log_warnings: list[str],
) -> int:
    """Populate the staging folder with new symlinks, playlist.m3u8 and, when
    the format can hold the album, playlist.cue.

    Returns the count of symlinks created (used by callers that want to
    surface a "linked N of M" toast).

    Raises `FileNotFoundError` in strict mode if any track is missing.
    """
    width = 3 if len(album.track_paths) > 99 else 2
    used_titles: set[str] = set()
    cue_entries: list[tuple[str, Path, Any]] = []
    created = 0
    can_symlink = _supports_symlinks(staging)
    if not can_symlink:
        # Playlist-only export (Spec 22 INV-22-1): the M3U still lists every
        # track; we just skip the numbered symlink entries. One warning, not
        # one-per-track.
        log_warnings.append("symlinks unavailable on this filesystem; playlist-only export")
    for i, track_path_str in enumerate(album.track_paths, start=1):
        track_path = Path(track_path_str)  # list[str] on disk; coerce here
        track = library.find(track_path)
        if track is None or getattr(track, "is_missing", False):
            if strict:
                raise FileNotFoundError(
                    f"strict export: missing track at position {i}: {track_path}"
                )
            log_warnings.append(f"missing track at position {i}: {track_path}")
            continue
        if _cannot_be_listed(track_path):
            log_warnings.append(
                f"skipping track whose path a playlist cannot hold: {track_path!r}"
            )
            continue
        if not can_symlink:
            # Playlist-only: no numbered entry; the M3U and CUE name the song file.
            cue_entries.append((str(track_path), track_path, track))
            continue
        ext = _ext_for_symlink(track_path.suffix)
        title = sanitise_title(_track_title(track, track_path))
        prefix = f"{i:0{width}d}"
        if not title:
            title = f"track-{prefix}"
        title = _dedup_title(title, used_titles)
        link_name = f"{prefix} - {title}{ext}"
        link = staging / link_name
        link.symlink_to(track_path)
        cue_entries.append((link_name, track_path, track))
        # Disk-read sanity check (TC-08-15): zero-byte target likely means a
        # truncated source. fh.read(N) returning empty bytes is the actual
        # signal; a raised OSError is the broken-symlink case. Logged only;
        # never aborts.
        try:
            with open(link, "rb") as fh:
                buf = fh.read(64)
            if len(buf) < _SYMLINK_SANITY_MIN_BYTES:
                log_warnings.append(
                    f"sanity-check: {link.name} target read 0 bytes (truncated source?)"
                )
        except OSError as exc:
            log_warnings.append(f"sanity-check failed for {link.name}: {exc}")
        created += 1

    # Render M3U inside staging; staging-folder exception per Spec 10.
    body = _render_m3u(album, library)
    (staging / PLAYLIST_FILENAME).write_text(body, encoding="utf-8", newline="\n")
    if len(cue_entries) > CUE_MAX_TRACKS:
        log_warnings.append(f"no CUE sheet: the format holds {CUE_MAX_TRACKS} songs at most")
    elif any('"' in file_name for file_name, _, _ in cue_entries):
        # Only a song's own path can hold one: numbered names are sanitised.
        log_warnings.append("no CUE sheet: a song's file name has a double quote in it")
    elif cue_entries:
        cue = _render_cue(album, cue_entries)
        (staging / CUE_FILENAME).write_text(cue, encoding="utf-8", newline="\n")
    return created


def _commit_export(folder: Path, staging: Path, *, strict: bool = False) -> None:
    """Promote staging into the live folder.

    Eventually-consistent within bounded time: the wipe-then-rename pattern
    has a brief window where the live folder may hold a partial commit.
    The drift-detection invariant in `is_export_fresh` repairs it on the
    next pass. Pre-existing real files (album.json, .approved, reports/,
    user files) are preserved - only symlinks, playlist.m3u8 and playlist.cue
    are mutated.

    A mid-loop OSError on `os.replace` (e.g. ENOSPC during dirent grow) is
    logged but does NOT delete stale entries that were not yet superseded;
    leaving the previous symlink set in place is preferable to producing a
    partial-promote + stale-unlink combination that is harder to recover.
    The drift-detection invariant flags the album for regen on the next
    pass either way.

    `strict=True` (called from `Album.approve()` via Spec 09
    §step:export-commit): a partial promote raises `ExportFailed` so the
    canonical approve sequence aborts before `step:render-tmp`. Without
    this, the report would render against a stale symlink set and the
    marker would land on top of a half-good live folder.
    """
    # 1. Snapshot existing symlinks.
    existing = {p.name: p for p in folder.iterdir() if p.is_symlink()}

    # 2. Promote new symlinks (everything in staging except the lists).
    new_names: set[str] = set()
    promote_failed = False
    for entry in staging.iterdir():
        if entry.name in (PLAYLIST_FILENAME, CUE_FILENAME):
            continue
        target = folder / entry.name
        try:
            os.replace(entry, target)
        except OSError as exc:
            logger.warning(
                "_commit_export: promote of %s failed (%s); aborting commit, "
                "leaving previous order in place",
                entry.name, exc,
            )
            promote_failed = True
            break
        new_names.add(entry.name)

    # 3. Unlink stale symlinks (existing - new) only if step 2 succeeded.
    if not promote_failed:
        for stale_name, stale_path in existing.items():
            if stale_name not in new_names:
                try:
                    stale_path.unlink()
                except FileNotFoundError:
                    pass
                except OSError as exc:
                    logger.warning(
                        "_commit_export: unlink stale %s failed: %s",
                        stale_name, exc,
                    )

    # 4. Promote playlist.m3u8, then playlist.cue, unless step 2 aborted. No CUE
    # sheet in staging means this album has none, so an old one goes.
    if not promote_failed:
        try:
            if (staging / PLAYLIST_FILENAME).exists():
                os.replace(staging / PLAYLIST_FILENAME, folder / PLAYLIST_FILENAME)
            if (staging / CUE_FILENAME).exists():
                os.replace(staging / CUE_FILENAME, folder / CUE_FILENAME)
            else:
                (folder / CUE_FILENAME).unlink(missing_ok=True)
        except OSError as exc:
            logger.warning(
                "_commit_export: playlist promote failed: %s; the live lists may be stale",
                exc,
            )
            promote_failed = True

    if promote_failed and strict:
        raise ExportFailed(
            "export commit failed mid-promote (strict mode); "
            "the live folder is in a partial state and the next regeneration "
            "will repair it"
        )


def _append_export_log(folder: Path, warnings: list[str]) -> None:
    """Append a warning summary to .export-log; rotate to last 10 entries.

    Best-effort: any OSError (read or write) is logged but does NOT abort
    the export pipeline - the live folder is already canonical at this
    point and a failed log write is a diagnostic loss, not data loss.
    """
    log_path = folder / EXPORT_LOG_FILENAME
    entries: list[str] = []
    if log_path.exists():
        try:
            existing = log_path.read_text(encoding="utf-8")
            entries = [ln for ln in existing.splitlines() if ln.strip()]
        except OSError as exc:
            logger.warning("_append_export_log: read %s failed: %s", log_path, exc)
            entries = []
    from datetime import UTC, datetime
    stamp = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    summary = "; ".join(warnings) if warnings else "ok"
    entries.append(f"{stamp} {summary}")
    entries = entries[-EXPORT_LOG_RETAIN:]
    try:
        log_path.write_text("\n".join(entries) + "\n", encoding="utf-8")
    except OSError as exc:
        logger.warning("_append_export_log: write %s failed: %s", log_path, exc)


def regenerate_album_exports(
    album: Any,
    library: Any,
    folder: Path,
    *,
    strict: bool = False,
    library_refresh: bool = True,
) -> tuple[int, list[str]]:
    """Top-level export pipeline (Spec 08 §Generation algorithm).

    Sequence:
      1. `library.refresh()` (gated on `library_refresh` for tests; called
         once per pass; TC-08-14).
      2. Wipe any prior `.export.new/` (TC-08-09).
      3. Build new symlinks + render `playlist.m3u8` and `playlist.cue` inside staging.
      4. `_commit_export` promotes staging into the live folder.
      5. Wipe staging.
      6. Append a warning summary to `.export-log` (rotated; TC-08-16).

    `strict=True` (called from `Album.approve()` via `step:export-staging`)
    raises `FileNotFoundError` on any missing track. Returns
    `(symlinks_created, warnings)` so the caller can surface a toast for
    skipped tracks / sanity-check failures.

    Permissions / disk-full / FS-error before staging.mkdir is converted to
    `ExportFailed`; callers can show a user-friendly error toast instead of
    a stack trace. The staging dir lives inside `folder`, so its renames
    never cross a filesystem.
    """
    if not folder.exists():
        # Spec 08 §Errors: don't silently mkdir; we may be racing a delete.
        raise FileNotFoundError(f"album folder missing: {folder}")
    staging = folder / STAGING_DIRNAME
    if library_refresh and hasattr(library, "refresh"):
        library.refresh()

    log_warnings: list[str] = []
    try:
        _wipe_staging(staging)
        staging.mkdir()
    except OSError as exc:
        raise ExportFailed(
            f"Cannot prepare export staging in {folder}: {exc}"
        ) from exc
    try:
        created = _build_staging(album, library, staging, strict=strict, log_warnings=log_warnings)
        _commit_export(folder, staging, strict=strict)
    finally:
        _wipe_staging(staging)
    _append_export_log(folder, log_warnings)
    return created, log_warnings




def cleanup_stale_staging(folder: Path) -> bool:
    """Wipe a leftover `.export.new/` from a prior crash. Returns True if
    something was actually wiped (caller may flag the album `needs_regen`).

    Called from `AlbumStore.load()` per album. TC-08-11.
    """
    staging = folder / STAGING_DIRNAME
    if staging.exists():
        shutil.rmtree(staging, ignore_errors=True)
        return True
    return False
