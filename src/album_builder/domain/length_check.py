"""Does an album fit a CD or a vinyl record? - Spec 05 TC-05-17 (MUSI-0416).

Pure logic: song lengths in seconds, in album order.
"""

from __future__ import annotations

CD_LIMIT = 79 * 60 + 57  # what a blank 80-minute CD holds (checked 2026-12-24)
CD_ADVISED = 78 * 60  # CD makers advise staying under this
VINYL_SIDE_LIMIT = 22 * 60  # 12-inch at 33 rpm; Disc Makers' advised maximum


def vinyl_split(lengths: list[float]) -> int:
    """How many songs go on side A so the longer side is as short as it can
    be, keeping the album order. Side A holds at least one song if any."""
    total = sum(lengths)
    best, best_longer, side_a = 0, float("inf"), 0.0
    for count, length in enumerate(lengths, start=1):
        side_a += length
        longer = max(side_a, total - side_a)
        if longer < best_longer:
            best, best_longer = count, longer
    return best
