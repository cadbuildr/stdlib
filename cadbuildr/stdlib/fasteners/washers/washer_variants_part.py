"""Washer variants: DIN 127 split spring lock washer and DIN 9021 fender washer."""

from typing import ClassVar

from cadbuildr.foundation import Part, Sketch, Extrusion
from cadbuildr.foundation.interfaces import NutSeat, ScrewHole
from cadbuildr.foundation.library import OneOf, part
from cadbuildr.stdlib.common import lathe_revolve, add_axial_anchors, require_option
from cadbuildr.stdlib.fasteners.washers.din125_part import Washer


def _washer_interfaces(washer, size: str, thickness: float) -> None:
    """Same contract as ``DIN125Washer``: sits on a hole face (``bottom``),
    offers one to the head / nut landing on it (``top``)."""
    washer.add_interface(NutSeat(size=size), "bottom")
    washer.add_interface(ScrewHole(size=size, depth=thickness), "top")


@part(
    category="Fasteners/Washers",
    name="Split Lock Washer",
    standard="DIN 127 B",
    description="Square-section spring ring with a radial split that bites into the joint to resist loosening.",
    catalog_id="din127-split-lock-washer",
    example={"size": "M6"},
)
class SplitLockWasher(Part):
    """Square-section spring ring with a radial split that bites into the joint to
    resist loosening.

    Example::

        from cadbuildr.stdlib.fasteners import SplitLockWasher

        SplitLockWasher(size="M6")

    Interfaces (default inputs, mm): ``bottom`` NutSeat at (0, 0, 0), facing
    -Z; ``top`` ScrewHole at (0, 0, 1.6), facing +Z.
    """

    # d1 = inner dia, d2 = outer dia, s = section size (square wire)
    TABLE: ClassVar[dict[str, dict[str, float]]] = {
        "M3": {"d1": 3.1, "d2": 6.2, "s": 0.8},
        "M4": {"d1": 4.1, "d2": 7.6, "s": 0.9},
        "M5": {"d1": 5.1, "d2": 9.2, "s": 1.2},
        "M6": {"d1": 6.1, "d2": 11.8, "s": 1.6},
        "M8": {"d1": 8.2, "d2": 14.8, "s": 2.0},
        "M10": {"d1": 10.2, "d2": 18.1, "s": 2.2},
        "M12": {"d1": 12.2, "d2": 21.1, "s": 2.5},
    }

    def __init__(self, size: OneOf[TABLE] = "M6"):
        """Args:
        size: metric size the washer fits (bore, outer diameter and section from ``TABLE``).
        """
        d = require_option(self.TABLE, size, what="size", owner="SplitLockWasher")
        ri, ro, s = d["d1"] / 2, d["d2"] / 2, d["s"]
        # Square-section annulus revolved into a flat ring.
        lathe_revolve(self, [(ri, 0), (ro, 0), (ro, s), (ri, s), (ri, 0)])
        self._cut_split(ri, ro, s)
        # Anchors: both faces + bore axis (flat model; spring twist not modeled).
        self.inner_radius, self.outer_radius, self.thickness = ri, ro, s
        add_axial_anchors(self, s)
        _washer_interfaces(self, size, s)
        self.paint("grey")
        self.size = size

    def _cut_split(self, ri, ro, s):
        """Remove a thin radial slice on +X so the ring reads as split."""
        gap = max(0.5, s * 0.5)
        sk = Sketch(self.xy())
        x0, x1 = ri - 0.5, ro + 0.5
        sk.pencil.move_to(x0, -gap / 2)
        sk.pencil.line_to(x1, -gap / 2)
        sk.pencil.line_to(x1, gap / 2)
        sk.pencil.line_to(x0, gap / 2)
        shape = sk.pencil.close()
        self.add_operation(Extrusion(shape, 0, s, cut=True))


@part(
    category="Fasteners/Washers",
    name="Fender Washer",
    standard="DIN 9021 / ISO 7093",
    description="Oversized-OD flat washer that spreads load over a wide area (~3× the bolt diameter).",
    catalog_id="din9021-fender-washer",
    example={"size": "M6"},
)
class FenderWasher(Washer):
    """Oversized-OD flat washer that spreads load over a wide area (~3× the bolt
    diameter).

    Example::

        from cadbuildr.stdlib.fasteners import FenderWasher

        FenderWasher(size="M6")

    Interfaces (default inputs, mm): ``bottom`` NutSeat at (0, 0, 0), facing
    -Z; ``top`` ScrewHole at (0, 0, 1.6), facing +Z.
    """

    TABLE: ClassVar[dict[str, dict[str, float]]] = {
        "M3": {"d1": 3.2, "d2": 9.0, "s": 0.8},
        "M4": {"d1": 4.3, "d2": 12.0, "s": 1.0},
        "M5": {"d1": 5.3, "d2": 15.0, "s": 1.2},
        "M6": {"d1": 6.4, "d2": 18.0, "s": 1.6},
        "M8": {"d1": 8.4, "d2": 24.0, "s": 2.0},
        "M10": {"d1": 10.5, "d2": 30.0, "s": 2.5},
        "M12": {"d1": 13.0, "d2": 37.0, "s": 3.0},
    }

    def __init__(self, size: OneOf[TABLE] = "M6"):
        """Args:
        size: metric size the washer fits (bore, outer diameter and thickness from ``TABLE``).
        """
        d = require_option(self.TABLE, size, what="size", owner="FenderWasher")
        super().__init__(
            outer_radius=d["d2"] / 2, inner_radius=d["d1"] / 2, thickness=d["s"]
        )
        _washer_interfaces(self, size, d["s"])
        self.paint("grey")
        self.size = size
