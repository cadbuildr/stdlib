"""Bolt circles: ``count`` holes on a pitch circle, the pattern shared by
actuator output flanges, motor faces, hubs, gear rims and pipe flanges.

One vendor-neutral type so a flange from one catalog and a seat from another
compare by value (:attr:`BoltCircle.key`)::

    from cadbuildr.stdlib.standards import BoltCircle

    c = BoltCircle(26, 6, "M3", depth=6)    # 6 x M3 tapped 6 deep on PCD 26
    c.key                                   # "6xM3@PCD26"
    c.drill_d, c.clearance_d                # 2.5, 3.4  (ISO 2306 / ISO 273 normal)
    c.points()                              # [(13.0, 0.0), (6.5, 11.26), ...]

Tap drill and clearance sizes come from :mod:`.threads` (never a local
table). ``hole`` is a metric thread (tapped) or a plain diameter in mm
(through hole, ``"3.4"``).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from ._common import StandardsError
from .threads import clearance_diameter, tap_drill

__all__ = ["BoltCircle"]

_THREAD = re.compile(r"M\d+(\.\d+)?(x\d+(\.\d+)?)?")


def _num(x: float) -> str:
    return f"{x:g}"


@dataclass(frozen=True)
class BoltCircle:
    """``count`` holes on a pitch circle of diameter ``pcd`` (mm).

    ``hole``: a metric thread (``"M3"``, tapped) or a plain diameter
    (``"3.4"``, through). ``depth``: thread depth, ``None`` for a through
    hole. ``angle0``: angle of the first hole from +X, degrees. ``pcd=0`` with
    ``count=1`` is one centre screw.
    """

    pcd: float
    count: int
    hole: str
    depth: Optional[float] = None
    angle0: float = 0.0

    def __post_init__(self) -> None:
        if self.count < 1:
            raise StandardsError("BoltCircle: count must be >= 1")
        if self.pcd < 0:
            raise StandardsError("BoltCircle: pcd must be >= 0")
        if not self.is_thread:
            try:
                float(self.hole)
            except ValueError:
                raise StandardsError(
                    f"BoltCircle: hole {self.hole!r} is neither a metric thread "
                    "('M3') nor a diameter in mm ('3.4')"
                ) from None

    @property
    def is_thread(self) -> bool:
        return bool(_THREAD.fullmatch(self.hole))

    @property
    def key(self) -> str:
        """Pattern key used by interfaces: ``6xM3@PCD26``, ``8xD3.4@PCD74``."""
        hole = self.hole if self.is_thread else f"D{_num(float(self.hole))}"
        return f"{self.count}x{hole}@PCD{_num(self.pcd)}"

    @property
    def drill_d(self) -> float:
        """Diameter in the part that carries the pattern: tap drill or the hole."""
        return tap_drill(self.hole) if self.is_thread else float(self.hole)

    @property
    def clearance_d(self) -> float:
        """Clearance hole for the part bolted to it (ISO 273 normal)."""
        return clearance_diameter(self.hole) if self.is_thread else float(self.hole)

    def points(self) -> List[Tuple[float, float]]:
        r = self.pcd / 2.0
        out = []
        for i in range(self.count):
            a = math.radians(self.angle0 + 360.0 * i / self.count)
            out.append((r * math.cos(a), r * math.sin(a)))
        return out

    def to_json(self) -> dict:
        return {
            "pcd": self.pcd,
            "count": self.count,
            "hole": self.hole,
            "depth": self.depth,
            "angle0": self.angle0,
            "key": self.key,
        }
