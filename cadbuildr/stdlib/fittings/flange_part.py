"""Pipe flange: EN 1092-1 Type 11 weld-neck or ASME B16.5 Class 150 (plate + raised face)."""

from __future__ import annotations

import math

from cadbuildr.foundation import Circle, Extrusion, Part, Point, Sketch, make_anchor
from cadbuildr.foundation.interfaces import ScrewHole
from cadbuildr.foundation.library import OneOf, part

from cadbuildr.stdlib.interfaces import Port
from cadbuildr.stdlib.standards.flanges import flange, flange_designations
from cadbuildr.stdlib.choices import pick

from ._profile import STEEL, revolve

__all__ = ["Flange"]

DESIGNATIONS = flange_designations()


@part(
    category="Fittings/Flanges",
    name="Pipe flange",
    standard="EN 1092-1 Type 11 PN10/16 / ASME B16.5 Class 150",
    description=(
        "Weld-neck pipe flange by designation: EN 1092-1 (hub, raised face) or ASME"
        " B16.5 Class 150 (plate + 1.6 mm raised face; hub not in the source)."
        " The gasket face carries a flange Port that only mates the same standard,"
        " size and class."
    ),
    configurations={
        "EN 1092-1 DN25 PN16": dict(designation="EN 1092-1 DN25 PN16"),
        "EN 1092-1 DN50 PN16": dict(designation="EN 1092-1 DN50 PN16"),
        "ASME B16.5 NPS 1 Class 150": dict(designation="ASME B16.5 NPS 1 Class 150"),
        "ASME B16.5 NPS 2 Class 150": dict(designation="ASME B16.5 NPS 2 Class 150"),
    },
    catalog_id="pipe-flange",
    example={"designation": "EN 1092-1 DN25 PN16"},
)
class Flange(Part):
    """A flange along +Z: weld end (or the pipe side of an ASME plate) at
    z = 0, gasket (raised) face at z = ``length``.

    EN 1092-1 Type 11 [S77][S78]: straight weld end N at the pipe OD E,
    hub tapering to F at the plate, plate K, raised face C x H; bore
    E - 2 D. The overall length M is read as weld end to raised-face top
    (interpretation of the wermac drawing letters). ASME B16.5 Class 150
    [S79]: plate (thickness - 1.6) plus the 1.6 mm raised face; the hub is
    not in the source, so the bore is the pipe OD (slip-on envelope).
    Bolt holes straddle the X / Y centre lines.

    Anchors: ``face`` (gasket face, +Z out; ``Port(kind="flange")`` with
    the bolt count as clock symmetry), ``weld_end`` (z = 0, +Z down;
    ``Port(kind="weld", size=pipe OD)``), ``bolt_<i>`` (plate face under
    each nut, +Z toward the gasket; ``ScrewHole``).

    Example::

        from cadbuildr.stdlib.fittings import Flange

        Flange(designation="EN 1092-1 DN25 PN16")

    Args:
        designation: flange standard, size and class.
        blind: no bore (blind flange envelope).
    """

    def __init__(
        self,
        designation: OneOf[DESIGNATIONS] = "EN 1092-1 DN25 PN16",
        blind: bool = False,
    ):
        designation = pick("designation", designation, DESIGNATIONS)
        f = flange(designation)
        self.spec = f
        L = f.length
        z_plate = L - f.rf_h - f.thickness
        r_in = 0.0 if blind else f.bore / 2.0
        pts = [(r_in, 0.0)]
        if f.neck is not None:
            neck_d, _, straight, _ = f.neck
            pts += [
                (f.pipe_od / 2.0, 0.0),
                (f.pipe_od / 2.0, straight),
                (neck_d / 2.0, z_plate),
            ]
        else:
            pts += [(f.od / 2.0, 0.0)]
        pts += [
            (f.od / 2.0, z_plate),
            (f.od / 2.0, z_plate + f.thickness),
            (f.rf_d / 2.0, z_plate + f.thickness),
            (f.rf_d / 2.0, L),
            (r_in, L),
        ]
        revolve(self, _dedupe(pts))

        n, rp = f.bolts, f.pcd / 2.0
        z_top = z_plate + f.thickness
        for i in range(n):
            a = 2.0 * math.pi * (i + 0.5) / n
            x, y = rp * math.cos(a), rp * math.sin(a)
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), x, y), f.hole / 2.0),
                    z_plate - 0.1,
                    z_top + 0.1,
                    cut=True,
                )
            )
            self.add_interface(
                ScrewHole(size=f.bolt, depth=f.thickness),
                self.add_anchor(make_anchor(f"bolt_{i}", (x, y, z_top))),
            )
        self.add_interface(
            Port(
                kind="flange",
                size=f"{f.standard} {f.size}",
                rating=f.rating,
                clock_symmetry=n,
            ),
            self.add_anchor(make_anchor("face", (0.0, 0.0, L))),
        )
        self.add_interface(
            Port(kind="weld", size=f.pipe_od),
            self.add_anchor(make_anchor("weld_end", (0.0, 0.0, 0.0), z_down=True)),
        )
        self.length, self.plate_z, self.bolt_count = L, z_plate, n
        self.paint(STEEL)


def _dedupe(pts):
    out = []
    for p in pts:
        if not out or (abs(out[-1][0] - p[0]) > 1e-9 or abs(out[-1][1] - p[1]) > 1e-9):
            out.append(p)
    return out
