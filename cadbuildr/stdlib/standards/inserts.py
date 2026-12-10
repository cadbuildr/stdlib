"""Holes for fastening into plastic: heat-set inserts and self-tapping screws.

::

    heat_set_insert("M3")                       # CNC Kitchen M3 x 5.7: hole 4.0, OD 4.6, wall 1.6
    heat_set_insert("M3", "short")              # 4.0 x 3.0
    heat_set_insert("M4", vendor="ruthex")      # RX-M4: hole 5.6 (CNC Kitchen: 5.7)
    heat_set_insert("1/4-20")                   # camera thread insert, hole 8.1
    self_tap_hole(3.0, "PC")                    # 2.55 mm pilot (0.85 d), boss 7.5, engage 6.0

Heat-set inserts: one table keyed by vendor, because hole sizes are
vendor-specific (M4 5.6 vs 5.7, M5 6.4 vs 6.5; M2 length 3.0 vs 4.0). Rows
come from the vendors' published hole sizes:

- ``cnckitchen`` (the default): CNC Kitchen "Dimensions and Guidelines"
  chart, https://cnckitchen.store/cdn/shop/files/Dimensions_and_Guidlines.png
  [S42]: D1 = insert OD, D2 = hole, W = minimum wall.
- ``ruthex``: a reseller reproduction of the Ruthex table,
  https://www.3djake.com/ruthex/m2-m3-m4-m5-threaded-insert-assortment-box
  [S43] (no Ruthex datasheet found). M2.5, M6 and M8 are unknown there.

Blind holes need depth >= L + 1 mm [S42]; the boss is OD + 2 W. The hole is
as modelled (the insert melts its way in). Self-tapping pilots follow the
thread-forming screw guidance for thermoplastics (EJOT PT / Delta PT style:
pilot = factor x d, boss outer diameter ~ 2.5 d, engagement ~ 2 d).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from ._common import UnknownSize, lookup, metric_diameter

__all__ = [
    "DEFAULT_INSERT_VENDOR",
    "HEAT_SET_INSERTS",
    "HEAT_SET_INSERT_VENDORS",
    "HeatSetInsert",
    "INSERT_THREAD_DIAMETERS",
    "SELF_TAP_FACTORS",
    "SelfTapHole",
    "heat_set_insert",
    "insert_size_key",
    "self_tap_hole",
]

# vendor -> size -> variant -> (hole Ø, insert length, insert outer Ø, min wall), mm.
HEAT_SET_INSERT_VENDORS: Dict[
    str, Dict[str, Dict[str, Tuple[float, float, float, float]]]
] = {
    # CNC Kitchen chart [S42]
    "cnckitchen": {
        "M1.6": {"standard": (2.2, 2.5, 2.5, 1.3)},
        "M2": {"standard": (3.2, 3.0, 3.6, 1.3)},
        "M2.5": {"standard": (4.0, 4.0, 4.6, 1.6)},
        "M3": {
            "standard": (4.0, 5.7, 4.6, 1.6),
            "short": (4.0, 3.0, 4.6, 1.6),
            "voron": (4.45, 4.0, 5.0, 1.6),
        },
        "M4": {"standard": (5.7, 8.1, 6.3, 2.1), "short": (5.7, 4.0, 6.3, 2.1)},
        "M5": {"standard": (6.5, 9.5, 7.1, 2.6), "short": (6.5, 5.8, 7.1, 2.6)},
        "M6": {"standard": (8.1, 12.7, 8.7, 3.3), "short": (8.1, 6.8, 8.7, 3.3)},
        "M8": {"standard": (9.7, 12.7, 10.2, 4.5), "short": (9.7, 6.8, 10.2, 4.5)},
        "M10": {"standard": (12.0, 12.7, 12.6, 6.0)},
        # camera / tripod threads (ISO 1222)
        "1/4-20": {"standard": (8.1, 12.7, 8.7, 3.3), "short": (8.1, 6.4, 8.7, 3.3)},
        "3/8-16": {"standard": (12.0, 12.7, 12.6, 6.0)},
    },
    # Ruthex table via reseller [S43]
    "ruthex": {
        "M2": {"standard": (3.2, 4.0, 3.6, 1.3)},
        "M3": {"standard": (4.0, 5.7, 4.6, 1.6)},
        "M4": {"standard": (5.6, 8.1, 6.3, 2.1)},
        "M5": {"standard": (6.4, 9.5, 7.1, 2.6)},
    },
}
DEFAULT_INSERT_VENDOR = "cnckitchen"

#: Back-compat view: size -> variant -> (hole, length, outer) of the default vendor.
HEAT_SET_INSERTS: Dict[str, Dict[str, Tuple[float, float, float]]] = {
    size: {v: row[:3] for v, row in variants.items()}
    for size, variants in HEAT_SET_INSERT_VENDORS[DEFAULT_INSERT_VENDOR].items()
}

#: Nominal thread diameter of the inch sizes (1/4" = 6.35, 3/8" = 9.525 mm).
INSERT_THREAD_DIAMETERS: Dict[str, float] = {"1/4-20": 6.35, "3/8-16": 9.525}

# Pilot hole = factor x nominal screw diameter, by thermoplastic.
SELF_TAP_FACTORS: Dict[str, float] = {
    "ABS": 0.80,
    "ASA": 0.80,
    "PC": 0.85,
    "PC/ABS": 0.82,
    "PA6": 0.75,
    "PA66": 0.75,
    "PA-GF30": 0.80,
    "PBT": 0.80,
    "POM": 0.75,
    "PP": 0.70,
    "PE": 0.70,
    "PLA": 0.80,
    "PETG": 0.80,
}


def insert_size_key(size) -> str:
    """``"M3"`` / ``3`` -> ``"M3"``; ``'1/4"-20'`` / ``"1/4-20 UNC"`` -> ``"1/4-20"``."""
    s = str(size).strip().replace('"', "").replace(" UNC", "").replace("UNC", "")
    if s in INSERT_THREAD_DIAMETERS:
        return s
    d, _ = metric_diameter(size)
    return f"M{d:g}"


@dataclass(frozen=True)
class HeatSetInsert:
    """A heat-set insert and the hole it is melted into (mm)."""

    size: str
    variant: str
    hole: float
    length: float
    outer: float
    wall: float = 1.6
    vendor: str = DEFAULT_INSERT_VENDOR

    @property
    def depth(self) -> float:
        """Blind hole depth: insert length + 1 mm for displaced plastic [S42]."""
        return round(self.length + 1.0, 3)

    @property
    def min_wall(self) -> float:
        """Plastic to leave around the insert: the vendor's W column [S42]."""
        return self.wall

    @property
    def boss(self) -> float:
        """Recommended boss outer diameter: insert outer Ø + 2 x ``min_wall``."""
        return round(self.outer + 2.0 * self.min_wall, 3)

    @property
    def thread_diameter(self) -> float:
        """Nominal diameter of the screw the insert takes."""
        if self.size in INSERT_THREAD_DIAMETERS:
            return INSERT_THREAD_DIAMETERS[self.size]
        return metric_diameter(self.size)[0]


def heat_set_insert(
    size: str = "M3", variant: str = "standard", vendor: str = DEFAULT_INSERT_VENDOR
) -> HeatSetInsert:
    """The heat-set insert for screw ``size`` (``"M1.6"``..``"M10"``,
    ``"1/4-20"``, ``"3/8-16"``), ``variant`` standard / short (/ voron for
    M3), from ``vendor`` (``cnckitchen`` default, ``ruthex``). A size the
    vendor's table does not list raises :class:`UnknownSize`."""
    key = insert_size_key(size)
    table = lookup(HEAT_SET_INSERT_VENDORS, vendor, "heat-set insert vendor")
    if key not in table and any(key in t for t in HEAT_SET_INSERT_VENDORS.values()):
        others = [v for v, t in HEAT_SET_INSERT_VENDORS.items() if key in t]
        raise UnknownSize(
            f"{vendor} {key} heat-set insert is unknown in the print-at-home map "
            f"(no published row); use vendor={others[0]!r} or pass your datasheet hole"
        )
    row = lookup(table, key, "heat-set insert size")
    hole, length, outer, wall = lookup(row, variant, f"{key} heat-set insert variant")
    return HeatSetInsert(key, variant, hole, length, outer, wall, vendor)


@dataclass(frozen=True)
class SelfTapHole:
    """Pilot, boss and engagement for a thread-forming screw into plastic (mm)."""

    diameter: float
    material: str
    pilot: float
    boss: float
    engagement: float


def self_tap_hole(diameter: float, material: str = "PLA") -> SelfTapHole:
    """Pilot hole for a thread-forming screw of nominal ``diameter`` (mm, or
    ``"M3"``) into ``material`` (a :data:`SELF_TAP_FACTORS` key)."""
    d, _ = metric_diameter(diameter)
    factor = lookup(SELF_TAP_FACTORS, material, "plastic for self-tapping")
    return SelfTapHole(
        diameter=d,
        material=str(material),
        pilot=round(factor * d, 3),
        boss=round(2.5 * d, 3),
        engagement=round(2.0 * d, 3),
    )
