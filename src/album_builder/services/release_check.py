"""What a music shop would ask to be better - Spec 09 TC-09-34 (MUSI-0415).

Notes for the approve dialog. They never stop an approval: most albums are
made to listen to and share, not to sell.
"""

from __future__ import annotations

import io
import logging
from pathlib import Path

import mutagen
from PIL import Image

from album_builder.domain.album import Album
from album_builder.domain.library import Library
from album_builder.domain.track import Track
from album_builder.i18n import tr
from album_builder.services.report import whole_pictures_only

logger = logging.getLogger(__name__)

# Bandcamp's published advice (MUSI-0415): art "at least 1400x1400px" and
# lossless 16-bit 44.1 kHz audio.
COVER_MIN_PIXELS = 1400
CD_SAMPLE_RATE = 44_100
CD_BITS = 16


def release_notes(album: Album, library: Library) -> list[str]:
    """What to improve before selling `album`, worst first; empty when
    nothing. Songs missing from disk are left to `report.list_warnings`."""
    tracks = [t for t in (library.find(p) for p in album.track_paths)
              if t is not None and not t.is_missing]
    if not tracks:
        return []
    notes = []
    size = _cover_size(album, tracks)
    if size is None:
        notes.append(tr("There is no cover picture that can be read."))
    elif min(size) < COVER_MIN_PIXELS or size[0] != size[1]:
        notes.append(tr(
            "The cover is {width} x {height} pixels. "
            "Shops ask for a square picture of at least {least} x {least}.",
            width=size[0], height=size[1], least=COVER_MIN_PIXELS))
    below = sum(1 for t in tracks if not has_cd_quality(t.path))
    if below:
        notes.append(tr(
            "Songs below CD quality, such as MP3: {count}. "
            "Shops ask for WAV, FLAC or AIFF files.", count=below))
    silent = sum(1 for t in tracks if not (t.lyrics_text or "").strip())
    if silent:
        notes.append(tr("Songs with no lyrics: {count}.", count=silent))
    return notes


def has_cd_quality(path: Path) -> bool:
    """True for lossless audio of at least 16 bits and 44.1 kHz, and for a
    file that cannot be read, since nothing is known against it."""
    try:
        info = getattr(mutagen.File(path), "info", None)
    except Exception as exc:  # a damaged file raises almost anything
        logger.warning("could not read the audio format of %s: %s", path, exc)
        return True
    if info is None:
        return True
    # AAC in an MP4 file also reports 16 bits; only its codec tells it apart.
    if getattr(info, "codec", "").startswith("mp4a"):
        return False
    # Lossy formats other than AAC report no bit depth at all.
    return (getattr(info, "bits_per_sample", 0) >= CD_BITS
            and getattr(info, "sample_rate", 0) >= CD_SAMPLE_RATE)


def _cover_size(album: Album, tracks: list[Track]) -> tuple[int, int] | None:
    """Width and height of the cover the report uses: the album's own, else
    its first song's, passing over one that cannot be read."""
    pictures = [tracks[0].cover_data]
    if album.cover_override:
        try:
            pictures.insert(0, Path(album.cover_override).read_bytes())
        except (OSError, ValueError) as exc:  # ValueError: a path with a null in it
            logger.warning("cover_override read failed: %s", exc)
    for data in pictures:
        if not data:
            continue
        try:
            with whole_pictures_only(), Image.open(io.BytesIO(data)) as image:
                image.load()  # the size alone would accept a cut-off picture
                return image.size
        except Exception as exc:  # Pillow raises several types on bad bytes
            logger.warning("cover cannot be read: %s", exc)
    return None
