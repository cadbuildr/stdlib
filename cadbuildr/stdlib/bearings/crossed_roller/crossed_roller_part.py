"""Crossed-roller bearings (THK RB-style, split outer ring).

One ring set carries radial, axial and moment loads, which is why robot
joints, turntables and rotary tables use it as their only output bearing.
Modeled as the inner + outer rings with the roller gap between them and the
seal band recessed on both faces; the rollers themselves are not modeled.
"""

from typing import ClassVar

from cadbuildr.foundation import Circle, Extrusion, Part, Point, Sketch
from cadbuildr.foundation.interfaces import BearingFace, Bore
from cadbuildr.foundation.library import OneOf, part
from cadbuildr.stdlib.common import BLACK_OXIDE, STEEL, add_axial_anchors, require_option


@part(
    category="Bearings/Crossed Roller Bearings",
    name="Crossed Roller Bearing",
    standard="THK RB series (RB2008 – RB10016), split outer ring",
    description="Crossed-roller bearing: inner and split outer ring with the roller gap and recessed seals; one bearing takes radial, axial and moment loads (robot joints, turntables).",
    configurations={
        "RB3010": dict(model="RB3010"),
        "RB5013": dict(model="RB5013"),
        "RB8016": dict(model="RB8016"),
    },
    catalog_id="crossed-roller-bearing",
    featured=True,
    example={"model": "RB5013"},
)
class CrossedRollerBearing(Part):
    # bore (d), outer diameter (D), width (B), roller pitch diameter (dp)
    TABLE: ClassVar[dict[str, dict[str, float]]] = {
        "RB2008": {"d": 20.0, "D": 36.0, "B": 8.0, "dp": 27.0},
        "RB2508": {"d": 25.0, "D": 41.0, "B": 8.0, "dp": 33.0},
        "RB3010": {"d": 30.0, "D": 55.0, "B": 10.0, "dp": 41.5},
        "RB4010": {"d": 40.0, "D": 65.0, "B": 10.0, "dp": 51.5},
        "RB5013": {"d": 50.0, "D": 80.0, "B": 13.0, "dp": 64.0},
        "RB6013": {"d": 60.0, "D": 90.0, "B": 13.0, "dp": 74.0},
        "RB7013": {"d": 70.0, "D": 100.0, "B": 13.0, "dp": 84.0},
        "RB8016": {"d": 80.0, "D": 120.0, "B": 16.0, "dp": 98.5},
        "RB10016": {"d": 100.0, "D": 140.0, "B": 16.0, "dp": 119.3},
    }

    def __init__(self, model: OneOf[TABLE] = "RB5013"):
        """Args:
        model: bearing designation (bore x outer diameter x width from ``TABLE``).
        """
        b = require_option(self.TABLE, model, what="model", owner="CrossedRollerBearing")
        bore_r, outer_r, width = b["d"] / 2, b["D"] / 2, b["B"]
        pitch_r = b["dp"] / 2
        gap = max(0.4, 0.01 * b["D"])  # running clearance between the rings
        seal_r_in = pitch_r - 0.22 * (pitch_r - bore_r)
        seal_r_out = pitch_r + 0.22 * (outer_r - pitch_r)
        seal_depth = min(1.0, 0.08 * width)
        split_w = min(0.6, 0.05 * width)  # split line of the outer ring

        def disc(r, z0, z1, cut=False):
            self.add_operation(
                Extrusion(Circle(Point(Sketch(self.xy()), 0, 0), r), z0, z1, cut=cut)
            )

        disc(outer_r, 0.0, width)  # outer ring
        disc(pitch_r + gap / 2, -1.0, width + 1.0, cut=True)  # free the inner ring
        disc(pitch_r - gap / 2, 0.0, width)  # inner ring
        disc(bore_r, -1.0, width + 1.0, cut=True)  # bore
        # Seal band recessed on both faces, straddling the roller gap.
        for z0, z1 in ((-1.0, seal_depth), (width - seal_depth, width + 1.0)):
            disc(seal_r_out, z0, z1, cut=True)
            disc(seal_r_in, z0, z1)
            disc(bore_r, z0 - 1.0, z1 + 1.0, cut=True)
        # Split line around the outer ring's cylindrical face (mid-width).
        ring_split = Extrusion(
            Circle(Point(Sketch(self.xy()), 0, 0), outer_r + 1.0),
            width / 2 - split_w / 2,
            width / 2 + split_w / 2,
            cut=True,
        )
        self.add_operation(ring_split)
        disc(outer_r - split_w, width / 2 - split_w / 2, width / 2 + split_w / 2)
        disc(pitch_r + gap / 2, width / 2 - split_w, width / 2 + split_w, cut=True)

        self.bore_radius, self.outer_radius, self.width = bore_r, outer_r, width
        self.pitch_radius = pitch_r
        add_axial_anchors(self, width)
        for face in ("bottom", "top"):
            self.add_interface(BearingFace(model=model, d=b["d"]), face)
        self.add_interface(Bore(d=b["d"]), "axis")
        self.paint(STEEL)
        self.seal_color = BLACK_OXIDE
        self.model = model
