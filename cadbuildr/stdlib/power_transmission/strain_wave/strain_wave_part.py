"""Strain-wave (harmonic) gear component set: circular spline, cup flexspline
and wave generator.

Sizing follows the Harmonic Drive convention: the size number is the pitch
circle diameter in tenths of an inch (size 20 = 50.8 mm). The flexspline has
two teeth fewer than the circular spline, so the reduction ratio is
``flexspline_teeth / 2`` (ratio 50 -> 100 / 102 teeth). Envelope dimensions
(spline OD and width, cup length, bores) are proportioned from the pitch
diameter; they are representative of CSF/CSG cup-type component sets, not a
copy of one manufacturer's table, so check a vendor drawing before machining
a housing around one.

Shared frame: +Z is the gear axis, z = 0 is the flexspline diaphragm (output)
side, and the three parts nest at the same origin, so a ``RigidJoint`` /
``RevoluteJoint`` on their ``axis`` anchors assembles the set.
"""

import math

from cadbuildr.foundation import (
    Circle,
    Ellipse,
    Extrusion,
    Part,
    Point,
    Polygon,
    Sketch,
)
from cadbuildr.foundation.interfaces import Bore, PlaneFace
from cadbuildr.foundation.library import OneOf, part
from cadbuildr.stdlib.common import ALUMINIUM, STEEL, add_axial_anchors, require_option

SIZES = {14: 14, 17: 17, 20: 20, 25: 25, 32: 32}
RATIOS = {50: 50, 80: 80, 100: 100}


def _as_int(value):
    """Catalog configurators pass choices as strings ("100"); accept both."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return value


def _geometry(size: int, ratio: int) -> dict:
    """Shared dimensions of one size / ratio (all in mm)."""
    size, ratio = _as_int(size), _as_int(ratio)
    require_option(SIZES, size, what="size", owner="StrainWaveGear")
    require_option(RATIOS, ratio, what="ratio", owner="StrainWaveGear")
    pitch_d = size * 2.54
    z_flex = 2 * ratio
    z_circ = z_flex + 2
    module = pitch_d / z_circ
    return {
        "pitch_d": pitch_d,
        "module": module,
        "z_flex": z_flex,
        "z_circ": z_circ,
        "spline_od": round(1.42 * pitch_d, 1),
        "spline_width": round(0.30 * pitch_d, 1),
        "cup_length": round(0.78 * pitch_d, 1),
        "wall": max(0.6, 0.02 * pitch_d),
        "hub_bore": round(0.22 * pitch_d, 1),
        "wg_bore": round(0.16 * pitch_d, 1),
    }


def _disc(part_, r, z0, z1, cut=False):
    part_.add_operation(
        Extrusion(Circle(Point(Sketch(part_.xy()), 0, 0), r), z0, z1, cut=cut)
    )


def _teeth(module: float, teeth: int) -> list[tuple[float, float]]:
    """Trapezoidal tooth ring (4 points per tooth): strain-wave teeth are
    fine-pitch (module ~0.2 - 0.5 mm), so a full involute adds thousands of
    vertices without changing what you see; tip / root circles and the tooth
    count match the gear's module."""
    rp = module * teeth / 2
    ra, rf = rp + module, rp - 1.25 * module
    pitch = 2 * math.pi / teeth
    tip, root = 0.22 * pitch, 0.30 * pitch  # half-widths (angle) at tip / root
    pts: list[tuple[float, float]] = []
    for i in range(teeth):
        c = i * pitch
        for r, a in ((rf, c - root), (ra, c - tip), (ra, c + tip), (rf, c + root)):
            pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


@part(
    category="Power Transmission/Strain Wave Gears",
    name="Strain Wave Circular Spline",
    standard="Harmonic Drive sizing (size 14 – 32, ratio 50 / 80 / 100), cup type",
    description="Rigid ring of a strain-wave gear set: internal teeth (two more than the flexspline) with a bolt circle on each face; it is the fixed part of the reduction.",
    configurations={
        "Size 14, 50:1": dict(size=14, ratio=50),
        "Size 20, 100:1": dict(size=20, ratio=100),
        "Size 32, 80:1": dict(size=32, ratio=80),
    },
    catalog_id="strain-wave-circular-spline",
    featured=True,
    example={"size": 20, "ratio": 100},
)
class CircularSpline(Part):
    def __init__(self, size: OneOf[SIZES] = 20, ratio: OneOf[RATIOS] = 100):
        """Args:
        size: Harmonic Drive size number (pitch diameter in 0.1 in).
        ratio: reduction ratio; sets the tooth counts (2 x ratio + 2 here).
        """
        g = _geometry(size, ratio)
        width, od = g["spline_width"], g["spline_od"]
        z0 = g["cup_length"] - width  # the spline sits over the cup's open end
        _disc(self, od / 2, z0, z0 + width)
        # Internal teeth: cut the circular spline's tooth form out of the ring.
        cutter = Polygon.from_points(
            Sketch(self.xy().get_parallel_plane(z0 - 1.0)),
            _teeth(g["module"], g["z_circ"]),
        )
        self.add_operation(Extrusion(cutter, 0.0, width + 2.0, cut=True))
        # Bolt circle through the ring (8 holes at mid-ring radius).
        rim_r = (od / 2 + g["pitch_d"] / 2 + g["module"]) / 2
        hole_r = max(1.6, 0.03 * od)
        hole = Extrusion(
            Circle(Point(Sketch(self.xy()), rim_r, 0.0), hole_r), z0 - 1.0, z0 + width + 1.0, cut=True
        )
        self.add_operation(hole)
        self.polar_pattern(hole, count=8, angle=360.0, axis=[0.0, 0.0, 1.0])

        self.size, self.ratio = _as_int(size), _as_int(ratio)
        self.teeth, self.module = g["z_circ"], g["module"]
        self.outer_diameter, self.width, self.offset = od, width, z0
        add_axial_anchors(self, width)
        self.add_interface(PlaneFace(), "bottom")
        self.add_interface(PlaneFace(), "top")
        self.paint(STEEL)


@part(
    category="Power Transmission/Strain Wave Gears",
    name="Strain Wave Flexspline (cup)",
    standard="Harmonic Drive sizing (size 14 – 32, ratio 50 / 80 / 100), cup type",
    description="Thin-walled cup with external teeth at its open end and a bolted diaphragm hub: the flexible output member of a strain-wave gear set.",
    configurations={
        "Size 14, 50:1": dict(size=14, ratio=50),
        "Size 20, 100:1": dict(size=20, ratio=100),
        "Size 32, 80:1": dict(size=32, ratio=80),
    },
    catalog_id="strain-wave-flexspline",
    featured=False,
    example={"size": 20, "ratio": 100},
)
class Flexspline(Part):
    def __init__(self, size: OneOf[SIZES] = 20, ratio: OneOf[RATIOS] = 100):
        """Args:
        size: Harmonic Drive size number (pitch diameter in 0.1 in).
        ratio: reduction ratio; the flexspline has 2 x ratio teeth.
        """
        g = _geometry(size, ratio)
        m, length, wall = g["module"], g["cup_length"], g["wall"]
        pitch_r = m * g["z_flex"] / 2
        root_r = pitch_r - 1.25 * m
        inner_r = root_r - wall
        band = g["spline_width"]  # toothed length matches the circular spline
        diaphragm = max(1.0, 0.04 * g["pitch_d"])
        # Cup wall up to the tooth band, then the toothed band.
        _disc(self, root_r, 0.0, length - band)
        teeth = Polygon.from_points(
            Sketch(self.xy().get_parallel_plane(length - band)),
            _teeth(m, g["z_flex"]),
        )
        self.add_operation(Extrusion(teeth, 0.0, band))
        _disc(self, inner_r, diaphragm, length + 1.0, cut=True)  # hollow cup
        # Diaphragm hub: thicker boss, bore and output bolt circle.
        hub_r = g["hub_bore"] / 2 + 0.12 * g["pitch_d"]
        _disc(self, hub_r, 0.0, 2.2 * diaphragm)
        _disc(self, g["hub_bore"] / 2, -1.0, 3.0 * diaphragm, cut=True)
        bolt = Extrusion(
            Circle(Point(Sketch(self.xy()), (g["hub_bore"] / 2 + hub_r) / 2, 0.0), max(1.1, 0.02 * g["pitch_d"])),
            -1.0, 3.0 * diaphragm, cut=True,
        )  # fmt: skip
        self.add_operation(bolt)
        self.polar_pattern(bolt, count=6, angle=360.0, axis=[0.0, 0.0, 1.0])

        self.size, self.ratio = _as_int(size), _as_int(ratio)
        self.teeth, self.module = g["z_flex"], m
        self.length, self.hub_bore = length, g["hub_bore"]
        add_axial_anchors(self, length)
        self.add_interface(PlaneFace(), "bottom")
        self.add_interface(Bore(d=g["hub_bore"]), "axis")
        self.paint(STEEL)


@part(
    category="Power Transmission/Strain Wave Gears",
    name="Strain Wave Generator",
    standard="Harmonic Drive sizing (size 14 – 32, ratio 50 / 80 / 100)",
    description="Elliptical cam with its thin flexible ball bearing, pressed into the flexspline's tooth band; the input shaft drives it through the bore.",
    configurations={
        "Size 14, 50:1": dict(size=14, ratio=50),
        "Size 20, 100:1": dict(size=20, ratio=100),
        "Size 32, 80:1": dict(size=32, ratio=80),
    },
    catalog_id="strain-wave-generator",
    featured=False,
    example={"size": 20, "ratio": 100},
)
class WaveGenerator(Part):
    def __init__(self, size: OneOf[SIZES] = 20, ratio: OneOf[RATIOS] = 100):
        """Args:
        size: Harmonic Drive size number (pitch diameter in 0.1 in).
        ratio: reduction ratio (sets the flexspline it fits).
        """
        g = _geometry(size, ratio)
        m = g["module"]
        root_r = m * g["z_flex"] / 2 - 1.25 * m
        inner_r = root_r - g["wall"]
        deflection = m  # radial wave amplitude: one module each way
        band = g["spline_width"]
        z0 = g["cup_length"] - band
        race = max(0.8, 0.05 * g["pitch_d"])  # flexible bearing race band
        sk = Sketch(self.xy().get_parallel_plane(z0))
        self.add_operation(
            Extrusion(Ellipse(center=Point(sk, 0, 0), a=inner_r + deflection, b=inner_r - deflection), 0.0, band)
        )
        # Groove between the flexible bearing's outer race and the cam plug.
        sk2 = Sketch(self.xy().get_parallel_plane(z0 + band))
        self.add_operation(
            Extrusion(
                Ellipse(center=Point(sk2, 0, 0), a=inner_r + deflection - race, b=inner_r - deflection - race),
                0.0, -0.15 * band, cut=True,
            )
        )  # fmt: skip
        self.add_operation(
            Extrusion(
                Ellipse(center=Point(sk2, 0, 0), a=inner_r + deflection - race - 0.6, b=inner_r - deflection - race - 0.6),
                0.0, -0.15 * band,
            )
        )  # fmt: skip
        _disc(self, g["wg_bore"] / 2, z0 - 1.0, z0 + band + 1.0, cut=True)

        self.size, self.ratio = _as_int(size), _as_int(ratio)
        self.major_radius, self.minor_radius = inner_r + deflection, inner_r - deflection
        self.width, self.bore, self.offset = band, g["wg_bore"], z0
        add_axial_anchors(self, band)
        self.add_interface(Bore(d=g["wg_bore"]), "axis")
        self.paint(ALUMINIUM)
