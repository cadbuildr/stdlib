"""BoltCircle: the vendor-neutral bolt pattern (flanges, hubs, actuators)."""

import math

import pytest

from cadbuildr.stdlib.standards import (
    BoltCircle,
    StandardsError,
    clearance_diameter,
    tap_drill,
)


def test_key_points_and_sizes_from_the_thread_tables():
    c = BoltCircle(26.0, 6, "M3", depth=6.0)
    assert c.key == "6xM3@PCD26"
    assert c.drill_d == tap_drill("M3") and c.clearance_d == clearance_diameter("M3")
    assert len(c.points()) == 6
    assert all(math.isclose(math.hypot(x, y), 13.0) for x, y in c.points())
    thru = BoltCircle(74.0, 8, "3.4")
    assert thru.key == "8xD3.4@PCD74" and not thru.is_thread and thru.drill_d == 3.4
    assert BoltCircle(0.0, 1, "M3").points() == [(0.0, 0.0)]
    assert BoltCircle(20.0, 4, "M2.5", angle0=45.0).to_json()["key"] == "4xM2.5@PCD20"


def test_nonsense_fails_loudly():
    with pytest.raises(StandardsError):
        BoltCircle(26.0, 0, "M3")
    with pytest.raises(StandardsError):
        BoltCircle(-1.0, 4, "M3")
    with pytest.raises(StandardsError, match="neither"):
        BoltCircle(26.0, 4, "bogus")
