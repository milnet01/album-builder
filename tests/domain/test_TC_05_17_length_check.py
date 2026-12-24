"""Where an album splits over two vinyl sides - Spec 05 TC-05-17."""

from __future__ import annotations

import pytest

from album_builder.domain.length_check import vinyl_split


# Spec: TC-05-17
@pytest.mark.parametrize("lengths, on_side_a", [
    ([], 0),
    ([200.0], 1),
    ([100.0, 100.0, 100.0, 100.0], 2),
    ([600.0, 100.0, 100.0, 100.0], 1),
    ([100.0, 100.0, 100.0, 600.0], 3),
    ([0.0, 0.0], 1),
])
def test_the_longer_side_is_as_short_as_it_can_be(lengths, on_side_a) -> None:
    assert vinyl_split(lengths) == on_side_a
