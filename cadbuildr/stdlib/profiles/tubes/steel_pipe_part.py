"""ASME B36.10M steel pipe by NPS and schedule."""

from __future__ import annotations

from cadbuildr.foundation import Circle, Extrusion, Part, Sketch, make_anchor
from cadbuildr.foundation.interfaces.features import ShaftFeature
from cadbuildr.foundation.library import Num, OneOf, part

from cadbuildr.stdlib.interfaces import PortEnd
from cadbuildr.stdlib.standards.pipes import B36_10M, pipe


@part(
    category="Profiles/Tubes",
    name="Steel pipe (B36.10M)",
    standard="ASME B36.10M Sch 40 / 80",
    description=(
        "Welded / seamless steel pipe: OD fixed by the NPS, wall by the schedule"
        " (B36.10M). Both ends carry a weld PortEnd that butts onto a flange's"
        " weld end; the outside is a Shaft for clamps and bores."
    ),
    configurations={
        "NPS 1 Sch 40": dict(size="1", schedule="40"),
        "NPS 2 Sch 80": dict(size="2", schedule="80"),
    },
    catalog_id="steel-pipe-b36-10m",
    example={"size": "1", "schedule": "40", "length": 300},
)
class SteelPipe(Part):
    """Pipe along +Z from 0 to ``length``. Anchors: ``end_a`` / ``end_b``
    (end faces, outward; ``ShaftEnd``), ``axis`` (``Shaft(OD)``) and
    ``weld_a`` / ``weld_b`` (same poses as the ends;
    ``PortEnd(kind="weld", size=OD)``).

    Example::

        from cadbuildr.stdlib.profiles.tubes import SteelPipe

        SteelPipe(size="1", schedule="40")

    Args:
        size: nominal pipe size (NPS).
        schedule: wall schedule.
        length: pipe length.
    """

    def __init__(
        self,
        size: OneOf[list(B36_10M)] = "1",
        schedule: OneOf[["40", "80"]] = "40",
        length: Num(min=20, max=6000, step=10, unit="mm") = 500.0,
    ):
        p = pipe(size, schedule)
        L = float(length)
        self.add_operation(Extrusion(Circle(Sketch(self.xy()).origin, p.od / 2.0), L))
        self.add_operation(
            Extrusion(Circle(Sketch(self.xy()).origin, p.id / 2.0), L, cut=True)
        )
        ShaftFeature(self, d=p.od, length=L)
        self.add_interface(
            PortEnd(kind="weld", size=p.od),
            self.add_anchor(make_anchor("weld_a", (0.0, 0.0, 0.0), z_down=True)),
        )
        self.add_interface(
            PortEnd(kind="weld", size=p.od),
            self.add_anchor(make_anchor("weld_b", (0.0, 0.0, L))),
        )
        self.spec, self.length = p, L
        self.outer_diameter, self.wall = p.od, p.wall
        self.paint("#6f7a84")
