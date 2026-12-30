"""ASME B16.5 flanges (classes 150 / 300 / 600, NPS 1/2 - 24), their gaskets
(ASME B16.20 spiral wound, ASME B16.21 flat ring) and bolting (stud bolt +
two ASME B18.2.2 heavy hex nuts), and ``bolt_up`` / ``FlangedJoint`` that
put a joint together with ``connect`` only.

Frames: the gasket face (top of the raised face) is z=0 with +Z out of the
face; the flange body is on -Z. Bolt holes straddle the centre lines
(B16.5 para 6.5). Interfaces: ``face`` (``PipeEnd`` FLG, class, RF),
``end_a`` (weld-neck BW end / slip-on socket), ``bolt_<i>``
(``FlangeBoltHole`` on the back face, group ``bolts``).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

from cadbuildr.foundation import Assembly, Circle, Extrusion, Point, Sketch
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.library import OneOf
from cadbuildr.stdlib._library import piping_assembly as assembly, piping_part as part

from . import _geom as g
from ._base import COLORS, PipingPart
from .errors import PipingError, UnknownSize
from .interfaces import FlangeBoltHole, LapBacking, NutFace, StudSeat
from .spec import pipe_spec
from .tables.b165 import (
    CLASSES,
    FLANGES,
    FLAT_RING,
    FLAT_RING_T,
    RAISED_FACE,
    RF_INCLUDED,
    SPIRAL_WOUND,
    STUD_LENGTH,
    SW_RING_T,
    SW_WINDING_T,
    bolt_tpi,
)
from .tables.pipe import SCHEDULES
from .tables.sizes import IN, canonical_nps

__all__ = [
    "BlindFlange",
    "FlangedJoint",
    "FlatRingGasket",
    "HeavyHexNut",
    "LapJointFlange",
    "SlipOnFlange",
    "SpiralWoundGasket",
    "StudBolt",
    "WeldNeckFlange",
    "bolt_up",
    "flange_row",
    "joint_grip",
]

FLANGE_SIZES = list(FLANGES[150])
SLIP_ON_INSET_EXTRA = 3.0  # Estimated: pipe end inset = wall + 3 mm from the face


def flange_row(nps: Any, pressure_class: Any) -> Tuple[str, int, Dict[str, float]]:
    try:
        cls = int(pressure_class)
    except (TypeError, ValueError):
        cls = None
    if cls not in CLASSES:
        raise UnknownSize(
            f"flange: class {pressure_class!r}; choose from {', '.join(map(str, CLASSES))}"
        )
    key = canonical_nps(nps, table=FLANGES[cls], owner="flange")
    return key, cls, FLANGES[cls][key]


class FlangeBase(PipingPart):
    """Disc, raised face and bolt holes shared by every B16.5 flange."""

    def _flange_setup(self, nps, pressure_class, kind):
        key, cls, row = flange_row(nps, pressure_class)
        self.nps, self.pressure_class, self.row, self.kind = key, cls, row, kind
        self.rf = RAISED_FACE[cls] if kind != "lap joint" else 0.0
        tf = row["tf_lj"] if kind == "lap joint" else row["tf"]
        self.tf = tf
        # Back face: classes 150 / 300 include the 1.6 mm raised face in tf.
        if kind == "lap joint" or RF_INCLUDED[cls]:
            self.z_back = -tf
        else:
            self.z_back = -(tf + self.rf)
        self.bolt_in = row["bolt"]
        self._setup(standard="ASME B16.5", material="carbon steel")

    def _face_profile(self) -> List[Tuple[float, float]]:
        """(r, z) from the flange OD at the back to the raised face, outer part."""
        row = self.row
        pts = [(row["O"] / 2, self.z_back)]
        if self.rf > 0:
            pts += [
                (row["O"] / 2, -self.rf),
                (row["R"] / 2, -self.rf),
                (row["R"] / 2, 0.0),
            ]
        else:
            pts += [(row["O"] / 2, 0.0)]
        return pts

    def _holes(self):
        row = self.row
        n, bc, hole = row["n"], row["BC"], row["hole"]
        sk = Sketch(g.plane(self, (0, 0, self.z_back - 1.0), (1, 0, 0), (0, 1, 0)))
        circles = []
        self.hole_positions = []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n  # straddle the centre lines
            x, y = bc / 2 * math.cos(a), bc / 2 * math.sin(a)
            self.hole_positions.append((x, y))
            circles.append(Circle(Point(sk, x, y), hole / 2))
        depth = -self.z_back + 2.0
        self.add_operation(Extrusion(circles, depth, cut=True))
        for i, (x, y) in enumerate(self.hole_positions):
            name = f"bolt_{i}"
            g.anchor(self, name, (x, y, self.z_back), (0, 0, -1), (1, 0, 0))
            self.add_interface(
                FlangeBoltHole(bolt=self.bolt_in, hole=round(hole, 2)),
                name,
                group="bolts",
            )
        # volume of the holes through the disc (raised face stays clear of the holes)
        return n * math.pi * (hole / 2) ** 2 * (self.disc_thickness())

    def disc_thickness(self) -> float:
        return -self.z_back - self.rf

    def _face_end(self):
        self._end(
            "face",
            (0, 0, 0),
            (0, 0, 1),
            (1, 0, 0),
            nps=self.nps,
            end="FLG",
            pressure_class=self.pressure_class,
            facing="RF",
        )

    def describe(self) -> str:
        facing = "" if self.kind == "lap joint" else " RF"
        return f"{self.kind.title()} flange NPS {self.nps} Class {self.pressure_class}{facing}"


@part(
    category="Piping/Flanges",
    name="Weld-neck flange (B16.5)",
    standard="ASME B16.5, raised face; weld end ASME B16.25",
    description="Weld-neck flange: raised face, tapered hub, bore to the pipe schedule, bolt holes on the B16.5 circle.",
    configurations={
        "NPS 4 Class 150": dict(nps="4", pressure_class=150),
        "NPS 6 Class 300 Sch 80": dict(nps="6", pressure_class=300, schedule="80"),
        "NPS 2 Class 600": dict(nps="2", pressure_class=600, schedule="80"),
    },
    example={"nps": "4", "pressure_class": 150},
)
class WeldNeckFlange(FlangeBase):
    """ASME B16.5 weld-neck flange; weld end ``end_a`` at z = -Y.

    Example::

        from cadbuildr.stdlib.piping import WeldNeckFlange

        WeldNeckFlange(nps="4", pressure_class=150)

    Other interfaces (default inputs, mm): ``bolt_<n>`` FlangeBoltHole (n = 0
    to 7), facing -Z; ``face`` PipeEnd at (0, 0, 0), facing +Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
        schedule: schedule of the pipe it is welded to (bore and weld-end wall).
    """

    def __init__(
        self,
        nps: OneOf[FLANGE_SIZES] = "4",
        pressure_class: OneOf[[150, 300, 600]] = 150,
        schedule: OneOf[list(SCHEDULES)] = "40",
    ):
        self._flange_setup(nps, pressure_class, "weld neck")
        row = self.row
        spec = pipe_spec(self.nps, schedule)
        self.spec = spec
        z_weld = (
            -row["Y_wn"]
            if RF_INCLUDED[self.pressure_class]
            else -(row["Y_wn"] + self.rf)
        )
        self.z_weld = z_weld
        if spec.ro > row["X"] / 2:
            raise PipingError("WeldNeckFlange: pipe OD larger than the hub")
        bevel = [(r, z_weld + s) for r, s in g.bevel_profile(spec.ri, spec.wall)]
        loop = (
            bevel
            + [(row["X"] / 2, self.z_back)]
            + self._face_profile()
            + [(spec.ri, 0.0)]
        )
        g.revolve_z(self, loop)
        self.profile = loop
        removed = self._holes()
        self.solid_volume = g.revolved_polygon_volume(loop) - removed
        self.estimated = [
            "hub: straight taper from X at the flange back to the pipe OD at the "
            "weld end (B16.5 fixes X, A, Y; the slope shape is the maker's)",
            "hub-to-back fillet not modelled",
        ]
        self._face_end()
        self._end(
            "end_a",
            (0, 0, z_weld),
            (0, 0, -1),
            (1, 0, 0),
            nps=self.nps,
            schedule=spec.schedule,
            od=spec.od,
            end="BW",
        )
        self.paint(COLORS["carbon steel"])


@part(
    category="Piping/Flanges",
    name="Slip-on flange (B16.5)",
    standard="ASME B16.5, raised face",
    description="Slip-on flange: raised face, short hub, bore over the pipe OD; the pipe sits inset for the inside fillet weld.",
    example={"nps": "4", "pressure_class": 150},
)
class SlipOnFlange(FlangeBase):
    """ASME B16.5 slip-on flange. ``end_a`` (end type SO) is where a plain
    pipe end sits: inset ``wall + 3 mm`` from the face (Estimated) for the
    inside fillet weld.

    Example::

        from cadbuildr.stdlib.piping import SlipOnFlange

        SlipOnFlange(nps="4", pressure_class=150)

    Other interfaces (default inputs, mm): ``bolt_<n>`` FlangeBoltHole (n = 0
    to 7), facing -Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
    """

    def __init__(
        self,
        nps: OneOf[FLANGE_SIZES] = "4",
        pressure_class: OneOf[[150, 300, 600]] = 150,
    ):
        self._flange_setup(nps, pressure_class, "slip on")
        row = self.row
        z_hub = (
            -row["Y_so"]
            if RF_INCLUDED[self.pressure_class]
            else -(row["Y_so"] + self.rf)
        )
        rb = row["B_so"] / 2
        loop = [(rb, z_hub), (row["X"] / 2, z_hub), (row["X"] / 2, self.z_back)]
        loop += self._face_profile() + [(rb, 0.0)]
        g.revolve_z(self, loop)
        self.profile = loop
        removed = self._holes()
        self.solid_volume = g.revolved_polygon_volume(loop) - removed
        spec = pipe_spec(self.nps, "40")
        inset = spec.wall + SLIP_ON_INSET_EXTRA
        self.inset = inset
        self.estimated = [
            f"pipe inset {inset:.1f} mm = wall + 3 mm (fillet-weld practice)"
        ]
        self._face_end()
        self._end(
            "end_a",
            (0, 0, -inset),
            (0, 0, 1),
            (1, 0, 0),
            nps=self.nps,
            od=spec.od,
            end="SO",
        )
        self.paint(COLORS["carbon steel"])


@part(
    category="Piping/Flanges",
    name="Blind flange (B16.5)",
    standard="ASME B16.5, raised face",
    description="Blind flange: solid disc with raised face and bolt holes.",
    example={"nps": "4", "pressure_class": 150},
)
class BlindFlange(FlangeBase):
    """ASME B16.5 blind flange.

    Example::

        from cadbuildr.stdlib.piping import BlindFlange

        BlindFlange(nps="4", pressure_class=150)

    Interfaces (default inputs, mm): ``bolt_<n>`` FlangeBoltHole (n = 0 to 7),
    facing -Z; ``face`` PipeEnd at (0, 0, 0), facing +Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
    """

    def __init__(
        self,
        nps: OneOf[FLANGE_SIZES] = "4",
        pressure_class: OneOf[[150, 300, 600]] = 150,
    ):
        self._flange_setup(nps, pressure_class, "blind")
        loop = [(0.0, self.z_back)] + self._face_profile() + [(0.0, 0.0)]
        g.revolve_z(self, loop)
        self.profile = loop
        removed = self._holes()
        self.solid_volume = g.revolved_polygon_volume(loop) - removed
        self._face_end()
        self.paint(COLORS["carbon steel"])


@part(
    category="Piping/Flanges",
    name="Lap-joint flange (B16.5)",
    standard="ASME B16.5",
    description="Lap-joint (backing) flange: flat face, radiused bore that clears the stub-end fillet; slides over a StubEnd.",
    example={"nps": "4", "pressure_class": 150},
)
class LapJointFlange(FlangeBase):
    """ASME B16.5 lap-joint flange. Its front face (``backing``, z=0) bears
    on a :class:`StubEnd` lap; the gasket face is the stub end's.

    Example::

        from cadbuildr.stdlib.piping import LapJointFlange

        LapJointFlange(nps="4", pressure_class=150)

    Other interfaces (default inputs, mm): ``bolt_<n>`` FlangeBoltHole (n = 0
    to 7), facing -Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
    """

    def __init__(
        self,
        nps: OneOf[FLANGE_SIZES] = "4",
        pressure_class: OneOf[[150, 300, 600]] = 150,
    ):
        self._flange_setup(nps, pressure_class, "lap joint")
        row = self.row
        rb, rc = row["B_lj"] / 2, row["r_lj"]
        z_hub = -row["Y_lj"]
        center = (rb + rc, -rc)
        loop: List[Any] = [
            (rb, z_hub),
            (row["X"] / 2, z_hub),
            (row["X"] / 2, self.z_back),
        ]
        loop += self._face_profile()
        loop += [
            (rb + rc, 0.0),
            g.arc_vertex(center, rc, math.radians(135), math.radians(180)),
        ]
        g.revolve_z(self, loop)
        self.profile = loop
        removed = self._holes()
        self.solid_volume = g.profile_volume(loop) - removed
        g.anchor(self, "backing", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.add_interface(LapBacking(nps=self.nps), "backing")
        self.paint(COLORS["carbon steel"])


# --------------------------------------------------------------------------- #
# gaskets
# --------------------------------------------------------------------------- #


class GasketBase(PipingPart):
    def _sides(self, nps, cls, thickness):
        self.thickness = thickness
        for name, z, d in (("side_a", 0.0, -1), ("side_b", thickness, 1)):
            self._end(
                name,
                (0, 0, z),
                (0, 0, d),
                (1, 0, 0),
                nps=nps,
                end="FLG",
                pressure_class=cls,
                facing="RF",
            )


@part(
    category="Piping/Gaskets",
    name="Flat ring gasket (B16.21)",
    standard="ASME B16.21",
    description="Non-metallic flat ring gasket for raised-face flanges: ID = pipe OD, OD inside the bolts.",
    example={"nps": "4", "pressure_class": 150},
)
class FlatRingGasket(GasketBase):
    """ASME B16.21 flat ring gasket (1.6 mm).

    Example::

        from cadbuildr.stdlib.piping import FlatRingGasket

        FlatRingGasket(nps="4", pressure_class=150, thickness=1.6)

    Interfaces (default inputs, mm): ``side_a`` PipeEnd at (0, 0, 0), facing
    -Z; ``side_b`` PipeEnd at (0, 0, 1.6), facing +Z.

    Args:
        nps: nominal pipe size.
        pressure_class: flange class it fits (sets the OD).
        thickness: 1.6 or 3.2 mm.
    """

    def __init__(
        self,
        nps: OneOf[list(FLAT_RING)] = "4",
        pressure_class: OneOf[[150, 300, 600]] = 150,
        thickness: OneOf[[1.6, 3.2]] = FLAT_RING_T,
    ):
        key = canonical_nps(nps, table=FLAT_RING, owner="FlatRingGasket")
        cls = int(pressure_class)
        if cls not in CLASSES:
            raise UnknownSize(
                f"FlatRingGasket: class {pressure_class!r}; choose 150, 300 or 600"
            )
        row = FLAT_RING[key]
        d_in, d_out = row[0], row[1 + CLASSES.index(cls)]
        t = float(thickness)
        if t not in (1.6, 3.2):
            raise UnknownSize("FlatRingGasket: B16.21 thickness 1.6 or 3.2 mm")
        self._setup(standard="ASME B16.21", material="gasket")
        self.nps, self.pressure_class, self.d_in, self.d_out = key, cls, d_in, d_out
        loop = [(d_in / 2, 0.0), (d_out / 2, 0.0), (d_out / 2, t), (d_in / 2, t)]
        g.revolve_z(self, loop)
        self.solid_volume = g.revolved_polygon_volume(loop)
        self._sides(key, cls, t)
        self.paint(COLORS["gasket"])

    def mass_kg(self) -> float:
        return self.volume_mm3() * 1e-9 * 1700.0  # Estimated: compressed fibre sheet

    def describe(self) -> str:
        return f"Flat ring gasket NPS {self.nps} Class {self.pressure_class} {self.thickness:g} mm"


@part(
    category="Piping/Gaskets",
    name="Spiral wound gasket (B16.20)",
    standard="ASME B16.20",
    description="Spiral wound gasket with inner and centering rings for raised-face B16.5 flanges.",
    example={"nps": "4", "pressure_class": 300},
)
class SpiralWoundGasket(GasketBase):
    """ASME B16.20 spiral wound gasket: inner ring (d1-d2), winding (d2-d3,
    4.45 mm), centering ring (d3-d4); rings 3.0 mm, centred on the winding.
    Modelled uncompressed (installed it compresses to about 3.3 mm).

    Example::

        from cadbuildr.stdlib.piping import SpiralWoundGasket

        SpiralWoundGasket(nps="4", pressure_class=300, inner_ring=True)

    Interfaces (default inputs, mm): ``side_a`` PipeEnd at (0, 0, 0), facing
    -Z; ``side_b`` PipeEnd at (0, 0, 4.45), facing +Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
        inner_ring: with the inner ring (B16.20 requires it for PTFE fillers and high classes).
    """

    def __init__(
        self,
        nps: OneOf[list(SPIRAL_WOUND[150])] = "4",
        pressure_class: OneOf[[150, 300, 600]] = 300,
        inner_ring: bool = True,
    ):
        cls = int(pressure_class)
        if cls not in SPIRAL_WOUND:
            raise UnknownSize(
                f"SpiralWoundGasket: class {pressure_class!r}; choose 150, 300 or 600"
            )
        key = canonical_nps(nps, table=SPIRAL_WOUND[cls], owner="SpiralWoundGasket")
        d1, d2, d3, d4 = SPIRAL_WOUND[cls][key]
        self._setup(
            standard="ASME B16.20",
            material="stainless steel",
            estimated=["modelled uncompressed (4.45 mm winding)"],
        )
        self.nps, self.pressure_class, self.dims = key, cls, (d1, d2, d3, d4)
        T, tr = SW_WINDING_T, SW_RING_T
        z0 = (T - tr) / 2
        rings = [((d2 / 2, 0.0), (d3 / 2, T))]
        if inner_ring:
            rings.append(((d1 / 2, z0), (d2 / 2, z0 + tr)))
        rings.append(((d3 / 2, z0), (d4 / 2, z0 + tr)))
        vol = 0.0
        for (ra, za), (rb, zb) in rings:
            loop = [(ra, za), (rb, za), (rb, zb), (ra, zb)]
            g.revolve_z(self, loop)
            vol += g.revolved_polygon_volume(loop)
        self.solid_volume = vol
        self._sides(key, cls, T)
        self.paint(COLORS["stainless steel"])

    def describe(self) -> str:
        return f"Spiral wound gasket NPS {self.nps} Class {self.pressure_class}"


# --------------------------------------------------------------------------- #
# bolting
# --------------------------------------------------------------------------- #

# ASME B18.2.2 heavy hex nuts: d (in) -> (width across flats F, thickness H), in.
HEAVY_HEX_NUT = {
    0.5: (0.875, 31 / 64), 0.625: (1.0625, 39 / 64), 0.75: (1.25, 47 / 64),
    0.875: (1.4375, 55 / 64), 1.0: (1.625, 63 / 64), 1.125: (1.8125, 1 + 7 / 64),
    1.25: (2.0, 1 + 7 / 32), 1.375: (2.1875, 1 + 11 / 32), 1.5: (2.375, 1 + 15 / 32),
    1.625: (2.5625, 1 + 19 / 32), 1.75: (2.75, 1 + 23 / 32), 1.875: (2.9375, 1 + 27 / 32),
    2.0: (3.125, 1 + 31 / 32),
}  # fmt: skip
BOLT_SIZES = sorted(HEAVY_HEX_NUT)


def _bolt_key(d: Any) -> float:
    try:
        v = round(float(d), 3)
    except (TypeError, ValueError):
        from .tables.sizes import nps_value

        v = round(nps_value(str(d)), 3)
    for k in BOLT_SIZES:
        if abs(k - v) < 0.01:
            return k
    raise UnknownSize(
        f"bolt diameter {d!r} in; B16.5 bolting uses {', '.join(f'{k:g}' for k in BOLT_SIZES)} in"
    )


def thread_data(d_in: float) -> Dict[str, float]:
    """UNC / 8UN external thread (ASME B1.1), mm: pitch, major, minor (basic,
    d - 1.299 p for the internal minor / 1.22687 p external)."""
    tpi = bolt_tpi(d_in)
    p = 1.0 / tpi
    return {
        "tpi": float(tpi),
        "pitch": p * IN,
        "major": d_in * IN,
        "minor_ext": (d_in - 1.22687 * p) * IN,
        "minor_int": (d_in - 1.08253 * p) * IN,
        "series": "UNC" if d_in <= 1.0 else "8UN",
    }


@part(
    category="Piping/Bolting",
    name="Heavy hex nut (B18.2.2)",
    standard="ASME B18.2.2 heavy hex nut, ASME B1.1 thread (cosmetic)",
    description="Heavy hex nut for flange studs, 30 degree chamfered both faces, bore at the thread minor diameter.",
    example={"diameter": 0.625},
)
class HeavyHexNut(PipingPart):
    """ASME B18.2.2 heavy hex nut; bearing face ``bearing`` at z=0.

    Example::

        from cadbuildr.stdlib.piping import HeavyHexNut

        HeavyHexNut(diameter=0.625)

    Args:
        diameter: bolt diameter (inches).
    """

    def __init__(self, diameter: OneOf[BOLT_SIZES] = 0.625):
        d = _bolt_key(diameter)
        F_in, H_in = HEAVY_HEX_NUT[d]
        F, H = F_in * IN, H_in * IN
        self._setup(standard="ASME B18.2.2", material="carbon steel")
        self.diameter, self.F, self.H = d, F, H
        self.thread = thread_data(d)
        rc = F / math.sqrt(3)  # corner radius
        hexagon = Sketch(self.xy())
        pts = [
            (rc * math.cos(math.radians(60 * i)), rc * math.sin(math.radians(60 * i)))
            for i in range(6)
        ]
        hexagon.pencil.move_to(*pts[0])
        for p in pts[1:]:
            hexagon.pencil.line_to(*p)
        self.add_operation(Extrusion(hexagon.pencil.close(), H))
        rb = self.thread["minor_int"] / 2
        g.cylinder_along(self, (0, 0, -1), (0, 0, 1), rb, H + 2, cut=True)
        # 30 deg chamfer from a circle of 0.95 F on both faces (B18.2.2 washer-face circle)
        r0 = 0.95 * F / 2
        t30 = math.tan(math.radians(30))
        lift = (rc + 1 - r0) * t30
        for z, s in ((0.0, 1), (H, -1)):
            tri = [(r0, z), (rc + 1, z), (rc + 1, z + s * lift)]
            if s < 0:
                tri = [(r0, z), (rc + 1, z + s * lift), (rc + 1, z)]
            g.revolve_z(self, tri, cut=True)
        hex_area = 1.5 * math.sqrt(3) * rc * rc
        # chamfer ring volume (corners only): integral of (hex area outside r) dz, numeric
        self.solid_volume = (
            hex_area * H - math.pi * rb * rb * H - 2 * _chamfer_removed(F, r0, t30)
        )
        g.anchor(self, "bearing", (0, 0, 0), (0, 0, -1), (1, 0, 0))
        self.add_interface(NutFace(bolt=d), "bearing")
        g.anchor(self, "top", (0, 0, H), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS["bolting"])

    def describe(self) -> str:
        return f"Heavy hex nut {self.diameter:g}-{int(self.thread['tpi'])} {self.thread['series']}"


def _chamfer_removed(F: float, r0: float, t30: float, n: int = 400) -> float:
    """Volume a 30-degree chamfer cone removes from one face of a hex prism:
    the integral over radius of (hex arc length outside r) * cone height."""
    rf, rc = F / 2, F / math.sqrt(3)
    total = 0.0
    dr = (rc - r0) / n
    for i in range(n):
        r = r0 + (i + 0.5) * dr
        if r <= rf:
            frac = 1.0
        else:
            # fraction of the circle of radius r inside the hexagon
            frac = 1.0 - 12 * math.acos(rf / r) / (2 * math.pi)
        total += 2 * math.pi * r * frac * (r - r0) * t30 * dr
    return total


@part(
    category="Piping/Bolting",
    name="Stud bolt (B16.5)",
    standard="ASME B16.5 bolting, ASME B1.1 thread (cosmetic), ASTM A193 B7",
    description="Fully threaded flange stud with chamfered points; seats mark where it crosses the two flange backs.",
    example={"diameter": 0.625, "length": 88.9},
)
class StudBolt(PipingPart):
    """Flange stud bolt along +Z from 0 to ``length``. ``seat_a`` /
    ``seat_b`` (``StudSeat``) sit ``grip`` apart, centred.

    Example::

        from cadbuildr.stdlib.piping import StudBolt

        StudBolt(diameter=0.625, length=88.9)

    Args:
        diameter: bolt diameter (inches).
        length: overall length (mm), B16.5 stud length.
        grip: distance between the two flange back faces (mm); default: length minus two nuts.
    """

    def __init__(
        self,
        diameter: OneOf[BOLT_SIZES] = 0.625,
        length: float = 88.9,
        grip: Optional[float] = None,
    ):
        d = _bolt_key(diameter)
        self._setup(standard="ASME B16.5 / ASTM A193 B7", material="carbon steel")
        L = float(length)
        th = thread_data(d)
        ro, rm = th["major"] / 2, th["minor_ext"] / 2
        nut_h = HEAVY_HEX_NUT[d][1] * IN
        grip = L - 2 * nut_h if grip is None else float(grip)
        if grip <= 0 or grip >= L:
            raise PipingError(
                f"StudBolt: grip {grip:g} mm does not fit a {L:g} mm stud"
            )
        self.diameter, self.length, self.grip, self.thread = d, L, grip, th
        c = ro - rm  # 45 degree point to the thread minor
        loop = [(0.0, 0.0), (rm, 0.0), (ro, c), (ro, L - c), (rm, L), (0.0, L)]
        g.revolve_z(self, loop)
        self.solid_volume = g.revolved_polygon_volume(loop)
        z0, z1 = (L - grip) / 2, (L + grip) / 2
        g.anchor(self, "seat_a", (0, 0, z0), (0, 0, 1), (1, 0, 0))
        g.anchor(self, "seat_b", (0, 0, z1), (0, 0, -1), (1, 0, 0))
        self.add_interface(StudSeat(bolt=d), "seat_a")
        self.add_interface(StudSeat(bolt=d), "seat_b")
        self.paint(COLORS["bolting"])

    def describe(self) -> str:
        return f"Stud bolt {self.diameter:g}-{int(self.thread['tpi'])} {self.thread['series']} x {self.length:g} mm"


# --------------------------------------------------------------------------- #
# joints
# --------------------------------------------------------------------------- #


def joint_grip(flange_a, flange_b, gasket) -> float:
    """Distance between the two flange back faces of a made-up joint."""

    def depth(f):
        if isinstance(f, LapJointFlange):
            return f.tf  # its face bears on the lap; the lap sits in front
        return -f.z_back

    grip = (
        depth(flange_a)
        + depth(flange_b)
        + (gasket.thickness if gasket is not None else 0.0)
    )
    for f in (flange_a, flange_b):
        lap = getattr(f, "stub_end", None)
        if lap is not None:
            grip += lap.spec.wall
    return grip


def bolt_up(
    asm,
    flange_a,
    flange_b,
    gasket=None,
    stud_length: Optional[float] = None,
    *,
    roll: float = 0.0,
    x_target: Optional[Sequence[float]] = None,
    connect_faces: bool = True,
):
    """Join two flanges (and a gasket) in ``asm`` with ``connect``: gasket on
    ``flange_a``'s face, ``flange_b`` on the gasket, then a stud and two nuts
    per bolt hole (the second stud seat closes a loop, so ``check()`` proves
    the grip). ``flange_a`` must already be placed; ``roll`` (degrees)
    clocks ``flange_b`` about the axis (keep it a multiple of 90 so the
    straddling holes line up); ``x_target`` (a world direction) clocks it so
    its face +X lands there instead. Bolt holes are paired by position, so a
    joint that closes a loop with misaligned holes raises
    :class:`PipingError`. Returns ``(studs, nuts)``."""
    if flange_a.pressure_class != flange_b.pressure_class:
        raise PipingError(
            f"bolt_up: class {flange_a.pressure_class} and {flange_b.pressure_class} flanges do not bolt together"
        )
    face_a = _gasket_face(flange_a)
    face_b = _gasket_face(flange_b)
    if connect_faces:
        if gasket is not None:
            asm.connect(gasket.interface("side_a"), face_a)
            seat = gasket.interface("side_b")
        else:
            seat = face_a
        if x_target is not None:
            roll = roll_to(asm, seat, x_target)
        asm.connect(face_b, seat, roll=roll)
    cls, nps = flange_a.pressure_class, flange_a.nps
    d = flange_a.bolt_in
    L = stud_length or STUD_LENGTH[cls][nps]
    grip = joint_grip(flange_a, flange_b, gasket)
    studs, nuts = [], []
    holes_b = _matching_holes(asm, flange_a, flange_b)
    for i in range(flange_a.row["n"]):
        stud = StudBolt(d, L, grip)
        asm.connect(stud.interface("seat_a"), flange_a.interface(f"bolt_{i}"))
        asm.connect(stud.interface("seat_b"), flange_b.interface(f"bolt_{holes_b[i]}"))
        for flange, j in ((flange_a, i), (flange_b, holes_b[i])):
            nut = HeavyHexNut(d)
            asm.connect(nut.interface("bearing"), flange.interface(f"bolt_{j}"))
            nuts.append(nut)
        studs.append(stud)
    return studs, nuts


def _gasket_face(flange):
    stub = getattr(flange, "stub_end", None)
    return stub.interface("face") if stub is not None else flange.interface("face")


def world_frame(asm, anchor):
    """(origin, x axis, z axis) of ``anchor`` in ``asm`` coordinates."""
    from cadbuildr.foundation.compute_functions import component_frames
    from cadbuildr.foundation.math_utils import quaternion_to_axes, tf_relative_to_frame

    t, q = tf_relative_to_frame(anchor.frame, component_frames(asm))
    axes = quaternion_to_axes(q)
    return tuple(t), tuple(axes[0]), tuple(axes[2])


def roll_to(asm, node, x_target) -> float:
    """``roll`` (degrees) for ``connect(child_end, node, roll=...)`` that puts
    the child end's +X on ``x_target``: a mate maps the child end frame onto
    ``node``'s anchor turned by ``roll`` about +Z and flipped about X, so the
    child +X is the parent +X turned by ``roll``."""
    _, x, z = world_frame(asm, node.anchor)
    y = g.cross(z, x)
    return math.degrees(math.atan2(g.dot(x_target, y), g.dot(x_target, x)))


def _matching_holes(asm, fa, fb) -> List[int]:
    """For each bolt hole of ``fa``, the hole of ``fb`` on the same stud line
    (nearest in the plane of the joint)."""
    n = fa.row["n"]
    _, _, axis = world_frame(asm, _gasket_face(fa).anchor)

    def flat(p):
        return g.sub(p, g.scale(axis, g.dot(p, axis)))

    pa = [flat(world_frame(asm, fa.interface(f"bolt_{i}").anchor)[0]) for i in range(n)]
    pb = [flat(world_frame(asm, fb.interface(f"bolt_{j}").anchor)[0]) for j in range(n)]
    out = []
    for i, p in enumerate(pa):
        j = min(range(n), key=lambda k: g.norm(g.sub(pb[k], p)))
        miss = g.norm(g.sub(pb[j], p))
        if miss > 0.5:
            raise PipingError(
                f"bolt_up: bolt hole {i} misses the mating flange's holes by {miss:.1f} mm; "
                "clock the flange (roll= a multiple of 90 deg)"
            )
        out.append(j)
    return out


FLANGE_TYPES = {
    "weld neck": WeldNeckFlange,
    "slip on": SlipOnFlange,
    "blind": BlindFlange,
}


def make_flange(kind: str, nps: str, cls: int, schedule: str = "40"):
    if kind == "weld neck":
        return WeldNeckFlange(nps, cls, schedule)
    if kind == "slip on":
        return SlipOnFlange(nps, cls)
    if kind == "blind":
        return BlindFlange(nps, cls)
    raise PipingError(f"flange kind {kind!r}; choose weld neck, slip on or blind")


@assembly(
    category="Piping/Flanges",
    name="Flanged joint (B16.5)",
    standard="ASME B16.5 / B16.20 / B16.21",
    description="Two B16.5 flanges, a gasket, stud bolts and heavy hex nuts, all placed by connect.",
    configurations={
        "NPS 4 Class 150 WN + flat ring": dict(nps="4", pressure_class=150),
        "NPS 6 Class 300 WN + spiral wound": dict(
            nps="6", pressure_class=300, gasket="spiral wound"
        ),
        "NPS 2 Class 600 WN + blind": dict(
            nps="2", pressure_class=600, flange_b="blind", gasket="spiral wound"
        ),
    },
    example={"nps": "4", "pressure_class": 150},
)
class FlangedJoint(Assembly):
    """A bolted B16.5 joint. Exposes ``end_a`` / ``end_b`` (the flanges' pipe
    ends) so a run connects pipes to it.

    Example::

        from cadbuildr.stdlib.piping import FlangedJoint

        FlangedJoint(nps="4", pressure_class=150)

    Frame (default inputs, mm): ``end_a`` PipeEnd at (0, 0, -74.68), facing -Z;
    ``end_b`` PipeEnd at (0, 0, 76.28), facing +Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
        flange_a: weld neck or slip on.
        flange_b: weld neck, slip on or blind.
        gasket: flat ring (B16.21) or spiral wound (B16.20).
        schedule: pipe schedule (weld-neck bores).
    """

    def __init__(
        self,
        nps: OneOf[FLANGE_SIZES] = "4",
        pressure_class: OneOf[[150, 300, 600]] = 150,
        flange_a: OneOf[["weld neck", "slip on"]] = "weld neck",
        flange_b: OneOf[["weld neck", "slip on", "blind"]] = "weld neck",
        gasket: OneOf[["flat ring", "spiral wound"]] = "flat ring",
        schedule: OneOf[list(SCHEDULES)] = "40",
    ):
        key, cls, _ = flange_row(nps, pressure_class)
        fa = make_flange(flange_a, key, cls, schedule)
        fb = make_flange(flange_b, key, cls, schedule)
        if gasket == "flat ring":
            gk = FlatRingGasket(key, cls)
        elif gasket == "spiral wound":
            gk = SpiralWoundGasket(key, cls)
        else:
            raise PipingError(
                f"FlangedJoint: gasket {gasket!r}; choose flat ring or spiral wound"
            )
        self.flange_a, self.flange_b, self.gasket = fa, fb, gk
        self.ground(fa)
        self.studs, self.nuts = bolt_up(self, fa, fb, gk)
        self.grip = joint_grip(fa, fb, gk)
        self.expose(fa.interface("end_a"), "end_a")
        if "end_a" in fb.ends:
            self.expose(fb.interface("end_a"), "end_b")

    def __checks__(self):
        stud, nut = self.studs[0], self.nuts[0]
        spare = (stud.length - self.grip - 2 * nut.H) / 2
        pitch = stud.thread["pitch"]
        out = []
        if spare < -pitch:
            out.append(
                issue(
                    "error",
                    "piping.stud_engagement",
                    f"stud {stud.length:g} mm leaves {spare:.1f} mm past each nut: not fully engaged",
                    fix="use a longer stud (ASME B31.3 para 335.2.3: no more than one thread short)",
                )
            )
        return out

    def bom(self) -> List[Dict[str, Any]]:
        return bom_of(
            [self.flange_a, self.flange_b, self.gasket, *self.studs, *self.nuts]
        )


def bom_of(parts) -> List[Dict[str, Any]]:
    """Group part BOM records by description."""
    rows: Dict[str, Dict[str, Any]] = {}
    for p in parts:
        rec = p.__bom__()
        key = rec["description"]
        if key in rows:
            rows[key]["quantity"] += 1
            if rec.get("mass_kg") is not None:
                rows[key]["mass_kg"] = round(rows[key]["mass_kg"] + rec["mass_kg"], 3)
        else:
            rows[key] = dict(rec, name=(rec.get("extra") or {}).get("kind", type(p).__name__))
    return list(rows.values())
