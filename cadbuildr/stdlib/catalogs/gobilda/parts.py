"""goBILDA family templates: one parametric ``@part`` per product family.

Every template takes the vendor part number (``sku``, a ``OneOf`` over the
family's SKU table) so changing the SKU input swaps the part live, and
exposes goBILDA pattern interfaces (:mod:`.pattern`) on named anchors, so
parts join with ``assembly.connect`` — no coordinates.

Frames (mm):

* ``GoBildaChannel`` — length along X centred on the origin; the web's outer
  face on ``z=0``, the channel opening toward +Z. Pattern centres (the 14 mm
  holes) every 24 mm: ``web_<i>`` (normal -Z; ``web_<i>_r90`` the same centre
  clocked 90 deg, to run a channel across another) and, on the 48 mm tall 1120
  series, ``side_l_<i>`` / ``side_r_<i>`` (normals -Y / +Y). ``end_a`` /
  ``end_b`` are the end faces (normals -X / +X).
* ``GoBildaGridPlate`` — plate on ``z=0..t`` centred on the origin; pattern
  centres ``top_<ix>_<iy>`` (normal +Z) and ``bottom_<ix>_<iy>`` (-Z), named
  by grid hole index.
* ``GoBildaSonicHub`` — hub axis along +Z; ``face`` (z=0, normal -Z) is the
  threaded 16 mm pattern face; ``bore`` (z=t, normal +Z) the shaft bore.
* ``GoBildaNemaMount`` — plate on ``z=0..t``; ``mount`` (z=0, normal -Z) is
  the threaded goBILDA face, ``motor`` (z=t, normal +Z) the NEMA face a
  stdlib ``StepperMotor`` mates on.

Each class's BOM line comes from ``__bom__()`` (part number, vendor, product
URL, source pages); ``use_vendor_step=True`` swaps the parametric solid for
the user's cached vendor STEP (:mod:`cadbuildr.stdlib.catalogs.step_cache`) and
keeps every anchor and interface.
"""

from __future__ import annotations

from typing import Any, Callable, ClassVar, Dict, List, Tuple

from cadbuildr.foundation import (
    Circle,
    Extrusion,
    Hexagon,
    Part,
    Point,
    Rectangle,
    Sketch,
    SlotCenterToCenter,
    make_anchor,
)
from cadbuildr.foundation.interfaces import BearingSeat, Bore, NemaFace
from cadbuildr.foundation.helpers import anchor_plane
from cadbuildr.foundation.library import OneOf
from cadbuildr.stdlib._library import catalogs_part as part

from ..core import Family, bom_for, lookup, register_family, register_vendor
from ..step_cache import vendor_step
from . import skus
from ._hub_profiles import PROFILES as HUB_PROFILES
from .pattern import (
    BEARING_MODEL,
    BORE_D,
    GRID,
    HOLE_D,
    M4_TAP_D,
    PITCH,
    SOURCES as PATTERN_SOURCES,
    GoBildaPatternTapped,
    GoBildaPatternThru,
    channel_face,
    channel_face_patterns,
    grid_line,
    grid_points,
    pattern_points,
    patterns_fitting,
)

__all__ = [
    "GoBildaChannel",
    "GoBildaGridPlate",
    "GoBildaNemaMount",
    "GoBildaSonicHub",
    "NEMA",
]

STEP = "https://www.gobilda.com/content/step_files/{}.zip"
ALUMINIUM = "#c9ccd1"
POLY_CLEAR = "#cfe8f3"
POLY_BLACK = "#2b2d31"

register_vendor(skus.VENDOR)

CHANNELS = skus.table(skus.channel_rows())
GRID_PLATES = skus.table(skus.grid_plate_rows())
SONIC_HUBS = skus.table(skus.hub_rows())
NEMA_MOUNTS = skus.table(skus.nema_mount_rows())

#: Channel wall and web thickness (1120 drawing and STEP: 2.5 mm).
WALL = 2.5
#: Grid hole diameter per series (STEP: 4.0 mm; 4.05 mm on the 1143).
CHANNEL_HOLE_D = {"1120": 4.0, "1121": 4.0, "1143": 4.05}
#: Low-side wall holes: 8 mm from the web's outer face (1121 / 1143 STEP).
LOW_SIDE_HOLE_Z = 8.0


def _row_params(
    table: Dict[str, Dict[str, Any]], sku: str, what: str
) -> Dict[str, Any]:
    if sku not in table:
        raise ValueError(
            f"{what}: unknown goBILDA part number {sku!r}; known: {', '.join(table)}"
        )
    return table[sku]


def _solid(
    self: Part, sku: str, use_vendor_step: bool, build: Callable[[], None]
) -> None:
    """The parametric solid, or the user's cached vendor STEP."""
    if use_vendor_step:
        self.add_operation(vendor_step("gobilda", sku))
    else:
        build()


def _holes(sketch: Sketch, points, d: float) -> List[Any]:
    return [Circle(Point(sketch, float(x), float(y)), d / 2.0) for x, y in points]


def _slots(sketch: Sketch, segments, width: float) -> List[Any]:
    return [
        SlotCenterToCenter(
            Point(sketch, float(u1), float(v1)),
            Point(sketch, float(u2), float(v2)),
            width,
        )
        for (u1, v1), (u2, v2) in segments
    ]


def _polygon(sketch: Sketch, pts) -> Any:
    sketch.pencil.move_to(*pts[0])
    for x, y in pts[1:]:
        sketch.pencil.line_to(x, y)
    return sketch.pencil.close()


def _pattern_cut(
    sketch: Sketch, length, stations, center_v, v_room, hole_d
) -> List[Any]:
    """Every hole of one goBILDA channel face (see ``pattern.channel_face``)."""
    bores, holes, slots = channel_face(length, stations, center_v, v_room)
    return (
        _holes(sketch, bores, BORE_D)
        + _holes(sketch, holes, hole_d)
        + _slots(sketch, slots, hole_d)
    )


class _GoBildaPart:
    """BOM data for every goBILDA template (cadbuildr-bom calls ``__bom__``)."""

    def __bom__(self) -> Dict[str, Any]:
        row = lookup(f"gobilda:{self.sku}")
        out = bom_for(row)
        material = row.params.get("material")
        if material:
            out["material"] = material
        return out


# --------------------------------------------------------------------------- #
# Channels (1120 U-Channel, 1121 Low-Side, 1143 Mini Low-Side)
# --------------------------------------------------------------------------- #


@part(
    category="goBILDA/Channel",
    name="goBILDA U-Channel",
    standard="goBILDA 8 mm grid",
    bom={"part_number": "{sku}"},
    configurations={
        "1120 U-Channel, 5 hole (144 mm)": dict(sku="1120-0005-0144"),
        "1120 U-Channel, 9 hole (240 mm)": dict(sku="1120-0009-0240"),
        "1121 Low-Side, 5 hole (144 mm)": dict(sku="1121-0005-0144"),
        "1143 Mini Low-Side, 3 hole (96 mm)": dict(sku="1143-0003-0096"),
    },
)
class GoBildaChannel(_GoBildaPart, Part):
    """goBILDA aluminium U-channel (1120 / 1121 low-side / 1143 mini low-side).

    Measured from the vendor STEP files 1120-0001-0048.zip, 1121-0001-0048.zip
    and 1143-0001-0048.zip (https://www.gobilda.com/content/step_files/):
    sections 48 x 48 / 48 x 12 / 32 x 12 mm, 2.5 mm wall and web, sharp
    corners; 4 mm holes (4.05 mm on the 1143) on the 8 mm grid; 14 mm holes
    every 24 mm; around each 14 mm hole (and the two virtual ones at the
    ends) the nearest four grid holes removed, the clocked 16 mm square
    drilled (round across the face, joined into 11.31..12.69 mm slots along
    it) and the diagonal holes slotted 0.49 mm outward; low-side walls with a
    hole every 8 mm, 8 mm from the web's outer face.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaChannel

        GoBildaChannel(sku="1120-0005-0144")

    Interfaces (default inputs, mm): ``web_<n>`` GoBildaPatternThru (n = 0 to
    4), facing -Z; ``web_<n>_r90`` GoBildaPatternThru (n = 0 to 4), facing -Z;
    ``seat_web_<n>`` BearingSeat (n = 0 to 4), facing -Z; ``side_l_<n>``
    GoBildaPatternThru (n = 0 to 4), facing -Y; ``seat_side_l_<n>`` BearingSeat
    (n = 0 to 4), facing -Y; ``side_r_<n>`` GoBildaPatternThru (n = 0 to 4),
    facing +Y; ``seat_side_r_<n>`` BearingSeat (n = 0 to 4), facing +Y.

    Args:
        sku: goBILDA part number; series, hole count and length follow it.
        use_vendor_step: use the vendor STEP from your cache instead of the
            parametric model (download it yourself; see cadbuildr.stdlib.catalogs.store_step).
    """

    SKUS: ClassVar[dict] = CHANNELS

    def __init__(
        self,
        sku: OneOf[CHANNELS] = "1120-0005-0144",
        use_vendor_step: bool = False,
    ):
        p = _row_params(self.SKUS, sku, "GoBildaChannel")
        n, length = int(p["holes"]), float(p["length"])
        width, height, t = float(p["width"]), float(p["height"]), WALL
        half_l, half_w = length / 2.0, width / 2.0
        stations = [-half_l + PITCH * (i + 1) for i in range(n)]
        xs = [-half_l + GRID * k for k in range(1, int(round(length / GRID)))]
        has_sides = height >= 4 * GRID + HOLE_D + t  # room for a 32 mm column
        hole_d = CHANNEL_HOLE_D[p["series"]]

        def build() -> None:
            s = Sketch(self.yz())  # local x -> Y, local y -> Z
            pts = [
                (-half_w, height),
                (-half_w, 0.0),
                (half_w, 0.0),
                (half_w, height),
                (half_w - t, height),
                (half_w - t, t),
                (-half_w + t, t),
                (-half_w + t, height),
            ]
            s.pencil.move_to(*pts[0])
            for x, y in pts[1:]:
                s.pencil.line_to(x, y)
            self.add_operation(Extrusion(s.pencil.close(), -half_l, half_l))
            # Web: 14 mm holes, grid, clocked holes and slots.
            web = Sketch(self.xy())
            shapes = _pattern_cut(web, length, stations, 0.0, half_w - t, hole_d)
            self.add_operation(Extrusion(shapes, -1.0, t + 1.0, cut=True))
            side = Sketch(self.xz())  # local x -> X, local y -> Z
            if has_sides:
                zc = height / 2.0
                shapes = _pattern_cut(
                    side, length, stations, zc, height / 2.0 - t, hole_d
                )
            else:  # low-side wall: one hole every 8 mm, 8 mm up from the web
                shapes = _holes(side, [(x, LOW_SIDE_HOLE_Z) for x in xs], hole_d)
            self.add_operation(Extrusion(shapes, -half_w - 1.0, half_w + 1.0, cut=True))

        _solid(self, sku, use_vendor_step, build)

        self.sku, self.series = sku, p["series"]
        self.holes, self.length, self.width, self.height = n, length, width, height
        web_patterns = channel_face_patterns(half_w - t)
        side_patterns = channel_face_patterns(height / 2.0 - t)
        for i, x in enumerate(stations):
            a = self.add_anchor(make_anchor(f"web_{i}", (x, 0.0, 0.0), z_down=True))
            self.add_interface(GoBildaPatternThru(patterns=web_patterns), a)
            # Same pattern centre clocked 90 deg (the pattern is square): mate
            # by it to run this channel across the other part.
            a = self.add_anchor(
                make_anchor(
                    f"web_{i}_r90",
                    (x, 0.0, 0.0),
                    z_axis=(0.0, 0.0, -1.0),
                    x_axis=(0.0, 1.0, 0.0),
                )
            )
            self.add_interface(GoBildaPatternThru(patterns=web_patterns), a)
            # The 14 mm hole itself seats a 1611 flanged bearing.
            a = self.add_anchor(
                make_anchor(f"seat_web_{i}", (x, 0.0, 0.0), z_down=True)
            )
            self.add_interface(BearingSeat(model=BEARING_MODEL), a)
            if has_sides:
                for name, sy in (("side_l", -1.0), ("side_r", 1.0)):
                    a = self.add_anchor(
                        make_anchor(
                            f"{name}_{i}",
                            (x, sy * half_w, height / 2.0),
                            z_axis=(0.0, sy, 0.0),
                        )
                    )
                    self.add_interface(GoBildaPatternThru(patterns=side_patterns), a)
                    a = self.add_anchor(
                        make_anchor(
                            f"seat_{name}_{i}",
                            (x, sy * half_w, height / 2.0),
                            z_axis=(0.0, sy, 0.0),
                        )
                    )
                    self.add_interface(BearingSeat(model=BEARING_MODEL), a)
        self.add_anchor(
            make_anchor("end_a", (-half_l, 0.0, height / 2.0), z_axis=(-1.0, 0.0, 0.0))
        )
        self.add_anchor(
            make_anchor("end_b", (half_l, 0.0, height / 2.0), z_axis=(1.0, 0.0, 0.0))
        )
        self.paint(ALUMINIUM)


# --------------------------------------------------------------------------- #
# Grid plates (1116 aluminium, 1117 / 1127 polycarbonate)
# --------------------------------------------------------------------------- #


def _plate_stations(n: int) -> List[int]:
    """Hole indices that are pattern centres: the middle hole and every third
    one from it, keeping one hole of margin."""
    mid = (n - 1) // 2
    out = [i for i in range(mid % 3, n, 3) if 1 <= i <= n - 2]
    return out or ([mid] if n >= 3 else [])


@part(
    category="goBILDA/Plates",
    name="goBILDA Grid Plate",
    standard="goBILDA 8 mm grid",
    bom={"part_number": "{sku}"},
    configurations={
        "1116 Grid Plate 5x7": dict(sku="1116-0040-0056"),
        "1116 Grid Plate 7x11": dict(sku="1116-0056-0088"),
        "1117 Clear Polycarbonate 11x44": dict(sku="1117-0088-0352"),
    },
)
class GoBildaGridPlate(_GoBildaPart, Part):
    """goBILDA grid plate: 4 mm holes on the 8 mm grid, 4 mm from each edge.

    Published: hole counts, size = holes x 8 mm, 1.5 mm polycarbonate.

    Estimated: 1116 aluminium thickness 2.5 mm; sharp corners.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaGridPlate

        GoBildaGridPlate(sku="1116-0040-0056")

    Interfaces (default inputs, mm): ``top_2_3`` GoBildaPatternThru at (0, 0,
    2.5), facing +Z; ``bottom_2_3`` GoBildaPatternThru at (0, 0, 0), facing -Z.

    Args:
        sku: goBILDA part number; hole counts, size, material follow it.
        use_vendor_step: use the vendor STEP from your cache instead of the
            parametric model.
    """

    SKUS: ClassVar[dict] = GRID_PLATES

    def __init__(
        self,
        sku: OneOf[GRID_PLATES] = "1116-0040-0056",
        use_vendor_step: bool = False,
    ):
        p = _row_params(self.SKUS, sku, "GoBildaGridPlate")
        nx, ny, t = int(p["holes_x"]), int(p["holes_y"]), float(p["thickness"])
        w, h = nx * GRID, ny * GRID
        x0, y0 = -(nx - 1) * GRID / 2.0, -(ny - 1) * GRID / 2.0

        def hole_xy(ix: int, iy: int) -> Tuple[float, float]:
            return x0 + ix * GRID, y0 + iy * GRID

        def build() -> None:
            sk = Sketch(self.xy())
            self.add_operation(
                Extrusion(Rectangle.from_center_and_sides(Point(sk, 0, 0), w, h), t)
            )
            holes = Sketch(self.xy())
            pts = [hole_xy(i, j) for i in range(nx) for j in range(ny)]
            self.add_operation(
                Extrusion(_holes(holes, pts, HOLE_D), -1.0, t + 1.0, cut=True)
            )

        _solid(self, sku, use_vendor_step, build)
        self.sku, self.series = sku, p["series"]
        self.holes_x, self.holes_y, self.thickness = nx, ny, t
        for ix in _plate_stations(nx):
            for iy in _plate_stations(ny):
                x, y = hole_xy(ix, iy)
                room_x = min(ix, nx - 1 - ix) * GRID + GRID / 2.0
                room_y = min(iy, ny - 1 - iy) * GRID + GRID / 2.0
                pat = ",".join(patterns_fitting(room_x, room_y, ("1", "16", "32")))
                if not pat:
                    continue
                top = self.add_anchor(make_anchor(f"top_{ix}_{iy}", (x, y, t)))
                bot = self.add_anchor(
                    make_anchor(f"bottom_{ix}_{iy}", (x, y, 0.0), z_down=True)
                )
                self.add_interface(GoBildaPatternThru(patterns=pat), top)
                self.add_interface(GoBildaPatternThru(patterns=pat), bot)
        self.paint(
            POLY_BLACK
            if p["series"] == "1127"
            else POLY_CLEAR
            if p["series"] == "1117"
            else ALUMINIUM
        )


# --------------------------------------------------------------------------- #
# Sonic hubs (1309)
# --------------------------------------------------------------------------- #

#: 1309 drawing: 32 mm profile, 8 mm long, 14 mm x 2 mm locating boss on
#: the mounting face, M4 thru-all on the 16 mm square, 7 mm A/F REX bore,
#: M4 x 14 pinch screws (3 mm hex).
HUB_LENGTH = 8.0
HUB_OD = 32.0
HUB_BOSS_D = 14.0
HUB_BOSS_H = 2.0
REX_AF = 7.0
#: Pinch screws (1309 STEP): M4 axes at 45 deg in the hub mid-plane,
#: 6.41 mm either side of the hub axis.
PINCH_OFFSET = 6.41
PINCH_D = 4.0


@part(
    category="goBILDA/Hubs",
    name="goBILDA Sonic Hub",
    standard="goBILDA 16 mm pattern",
    bom={"part_number": "{sku}"},
    configurations={
        "8mm REX bore": dict(sku="1309-0016-4008"),
        "8mm round bore": dict(sku="1309-0016-0008"),
        "6mm D-bore": dict(sku="1309-0016-1006"),
    },
)
class GoBildaSonicHub(_GoBildaPart, Part):
    """goBILDA Sonic Hub: 32 mm round hub, threaded M4 holes on the 16 mm pattern.

    Published (1309 drawing): 32 mm profile, 8 mm long, 14 x 2 mm locating
    boss on the mounting face (it sits in a 14 mm pattern hole), M4 thru-all
    holes on the 16 mm square, 8 mm REX bore 7 mm across flats, two M4 x 14
    pinch screws (listed in the BOM line, not modelled).

    Measured from the vendor STEP (1309-0016-4008 / -0008 / -1006 .zip):
    the lobed outline, the bore with the S-shaped clamp split and relief
    slots, the split boss (``_hub_profiles``), and the two pinch-screw axes.

    Estimated: pinch holes drawn as plain 4 mm holes through (the real ones
    are tapped on one side with a head counterbore on the other); threads
    are drawn at the 3.3 mm tap drill.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaSonicHub

        GoBildaSonicHub(sku="1309-0016-4008")

    Args:
        sku: goBILDA part number; the bore (8 mm REX, 8 mm round, 6 mm D) follows it.
        use_vendor_step: use the vendor STEP from your cache instead of the
            parametric model.
    """

    SKUS: ClassVar[dict] = SONIC_HUBS

    def __init__(
        self,
        sku: OneOf[SONIC_HUBS] = "1309-0016-4008",
        use_vendor_step: bool = False,
    ):
        p = _row_params(self.SKUS, sku, "GoBildaSonicHub")
        bore_d, kind = float(p["bore_d"]), p["bore"]

        prof = HUB_PROFILES[sku]

        def build() -> None:
            self.add_operation(
                Extrusion(_polygon(Sketch(self.xy()), prof["outline"]), HUB_LENGTH)
            )
            for half in prof["boss"]:
                self.add_operation(
                    Extrusion(_polygon(Sketch(self.xy()), half), -HUB_BOSS_H, 0.0)
                )
            self.add_operation(
                Extrusion(
                    _polygon(Sketch(self.xy()), prof["void"]),
                    0.0,
                    HUB_LENGTH + 1.0,
                    cut=True,
                )
            )
            taps = Sketch(self.xy())
            self.add_operation(
                Extrusion(
                    _holes(taps, pattern_points(["16"]), M4_TAP_D),
                    -1.0,
                    HUB_LENGTH + 1.0,
                    cut=True,
                )
            )
            c = 0.5**0.5
            for i, sgn in enumerate((-1.0, 1.0)):
                a = self.add_anchor(
                    make_anchor(
                        f"pinch_{i}",
                        (
                            sgn * PINCH_OFFSET * c,
                            sgn * PINCH_OFFSET * c,
                            HUB_LENGTH / 2.0,
                        ),
                        z_axis=(c, -c, 0.0),
                    )
                )
                ps = Sketch(anchor_plane(a))
                self.add_operation(
                    Extrusion(
                        Circle(ps.origin, PINCH_D / 2.0),
                        -HUB_OD / 2.0,
                        HUB_OD / 2.0,
                        cut=True,
                    )
                )

        _solid(self, sku, use_vendor_step, build)
        self.sku, self.bore, self.bore_d = sku, kind, bore_d
        face = self.add_anchor(make_anchor("face", (0.0, 0.0, 0.0), z_down=True))
        self.add_interface(GoBildaPatternTapped(pattern="16"), face)
        b = self.add_anchor(make_anchor("bore", (0.0, 0.0, HUB_LENGTH)))
        self.add_interface(Bore(d=bore_d, fit=kind), b)
        self.paint(ALUMINIUM)

    def __bom__(self) -> Dict[str, Any]:
        out = super().__bom__()
        out["extra"] = {
            **out.get("extra", {}),
            "includes": "2x M4 x 0.7 x 14 mm socket head pinch screw, 3 mm hex",
        }
        return out


# --------------------------------------------------------------------------- #
# NEMA stepper face-tapped motor mounts (1700)
# --------------------------------------------------------------------------- #

#: NEMA frame: body square, mounting-hole square pitch, pilot (boss) diameter,
#: motor screw clearance — NEMA ICS 16 values as stepper makers publish them
#: (NEMA 14 / 17 match cadbuildr-stdlib's StepperMotor.TABLE).
NEMA: Dict[str, Dict[str, float]] = {
    "NEMA8": {"body": 20.3, "pitch": 16.0, "pilot": 15.0, "screw_d": 2.4},
    "NEMA11": {"body": 28.2, "pitch": 23.0, "pilot": 22.0, "screw_d": 2.9},
    "NEMA14": {"body": 35.2, "pitch": 26.0, "pilot": 22.0, "screw_d": 3.4},
    "NEMA17": {"body": 42.3, "pitch": 31.0, "pilot": 22.0, "screw_d": 3.4},
}
#: 1700 mount, measured from 1700-0016-0017.zip (NEMA 17): a 31.95 x 2 mm
#: disc (14 mm centre hole, diagonal 4 mm slots, M4 tapped on the clocked
#: 16 mm square) under four 8 mm arms on the axes (3 mm tall, from r 7.31)
#: ending in 8 mm round pads (3 mm taller, from r 17.92) that carry the
#: motor screws -- the motor sits rotated 45 deg, its bolt square on the arms.
#: Motor screw holes: 6.2 mm counterbore up to 2 mm below the pad top, then
#: the screw clearance (3.0 mm for M3).
MOUNT_DISC_D = 31.95
MOUNT_DISC_T = 2.0
MOUNT_ARM_W = 8.0
MOUNT_ARM_R0 = 7.31
MOUNT_ARM_T = 3.0
MOUNT_PAD_R0 = 17.92
MOUNT_PAD_T = 3.0
MOUNT_CB_D = 6.2
MOUNT_T = MOUNT_DISC_T + MOUNT_ARM_T + MOUNT_PAD_T
MOUNT_SCREW_D = {"NEMA8": 2.2, "NEMA11": 2.7, "NEMA14": 3.0, "NEMA17": 3.0}


@part(
    category="goBILDA/Motor Mounts",
    name="goBILDA NEMA Stepper Mount",
    standard="goBILDA 32 mm pattern / NEMA",
    bom={"part_number": "{sku}"},
    configurations={
        "NEMA 17": dict(sku="1700-0016-0017"),
        "NEMA 14": dict(sku="1700-0016-0014"),
    },
)
class GoBildaNemaMount(_GoBildaPart, Part):
    """goBILDA face-tapped stepper mount: NEMA face on one side, threaded
    goBILDA pattern on the other.

    Measured (NEMA 17, 1700-0016-0017 STEP): disc, arms, pads, counterbored
    motor screw holes, the clocked-16 mm tapped holes and diagonal slots
    (see the module constants). The motor's bolt square sits on the arms,
    rotated 45 deg (the ``motor`` anchor is clocked accordingly).

    Estimated: NEMA 8 / 11 / 14 drawn with the NEMA 17 disc and arm section
    and their own bolt circle; M2 / M2.5 clearance 2.2 / 2.7 mm; the 8 mm
    blind pockets under the clocked holes are not drawn.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaNemaMount

        GoBildaNemaMount(sku="1700-0016-0017")

    Args:
        sku: goBILDA part number; the NEMA frame size follows it.
        use_vendor_step: use the vendor STEP from your cache instead of the
            parametric model.
    """

    SKUS: ClassVar[dict] = NEMA_MOUNTS
    NEMA: ClassVar[dict] = NEMA

    def __init__(
        self,
        sku: OneOf[NEMA_MOUNTS] = "1700-0016-0017",
        use_vendor_step: bool = False,
    ):
        p = _row_params(self.SKUS, sku, "GoBildaNemaMount")
        frame = p["frame"]
        d = self.NEMA[frame]
        r_tip = d["pitch"] / 2.0 * 2.0**0.5  # bolt square, rotated onto the axes
        screw_d = MOUNT_SCREW_D[frame]
        axes = ((1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0))

        def build() -> None:
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), 0, 0), MOUNT_DISC_D / 2.0),
                    MOUNT_DISC_T,
                )
            )
            z1 = MOUNT_DISC_T + MOUNT_ARM_T
            for ux, uy in axes:
                arm = Sketch(self.xy())
                self.add_operation(
                    Extrusion(
                        _slots(
                            arm,
                            [
                                (
                                    (ux * MOUNT_ARM_R0, uy * MOUNT_ARM_R0),
                                    (ux * r_tip, uy * r_tip),
                                )
                            ],
                            MOUNT_ARM_W,
                        ),
                        MOUNT_DISC_T,
                        z1,
                    )
                )
                pad = Sketch(self.xy())
                self.add_operation(
                    Extrusion(
                        _slots(
                            pad,
                            [
                                (
                                    (ux * MOUNT_PAD_R0, uy * MOUNT_PAD_R0),
                                    (ux * r_tip, uy * r_tip),
                                )
                            ],
                            MOUNT_ARM_W,
                        ),
                        z1,
                        MOUNT_T,
                    )
                )
            # the arms' rounded inner ends must not close the centre opening
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), 0, 0), MOUNT_ARM_R0),
                    MOUNT_DISC_T,
                    MOUNT_T + 1.0,
                    cut=True,
                )
            )
            disc = Sketch(self.xy())
            _, _, slots = channel_face(48.0, [0.0], 0.0, 15.975)
            diag = [sg for sg in slots if abs(sg[0][1]) > 1e-6]
            self.add_operation(
                Extrusion(
                    [Circle(Point(disc, 0, 0), BORE_D / 2.0)]
                    + _holes(disc, pattern_points(["16c"]), M4_TAP_D)
                    + _slots(disc, [sg for sg in diag if abs(sg[0][0]) < 9], HOLE_D),
                    -1.0,
                    MOUNT_DISC_T + 1.0,
                    cut=True,
                )
            )
            tips = [(ux * r_tip, uy * r_tip) for ux, uy in axes]
            self.add_operation(
                Extrusion(
                    _holes(Sketch(self.xy()), tips, MOUNT_CB_D),
                    -1.0,
                    MOUNT_T - 2.0,
                    cut=True,
                )
            )
            self.add_operation(
                Extrusion(
                    _holes(Sketch(self.xy()), tips, screw_d),
                    -1.0,
                    MOUNT_T + 1.0,
                    cut=True,
                )
            )

        _solid(self, sku, use_vendor_step, build)
        self.sku, self.nema_frame = sku, frame
        mount = self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0), z_down=True))
        self.add_interface(GoBildaPatternTapped(pattern="16c"), mount)
        c = 0.5**0.5
        face = self.add_anchor(
            make_anchor(
                "motor", (0.0, 0.0, MOUNT_T), z_axis=(0.0, 0.0, 1.0), x_axis=(c, c, 0.0)
            )
        )
        self.add_interface(NemaFace(frame=frame), face)
        self.paint(ALUMINIUM)


# --------------------------------------------------------------------------- #
# Families (sources + approximations, shown in the vendor manifest)
# --------------------------------------------------------------------------- #

_ANODIZED = dict(material="aluminium", finish="clear anodized")

register_family(
    Family(
        vendor="gobilda",
        id="channel",
        name="U-Channel (1120 / 1121 / 1143)",
        cls=GoBildaChannel,
        category="Structure/Channel",
        sources=PATTERN_SOURCES
        + tuple(v[4] for v in skus.CHANNEL_SERIES.values())
        + (
            "https://www.gobilda.com/1120-series-u-channel-1-hole-48mm-length/",
            STEP.format("1120-0001-0048"),
            STEP.format("1121-0001-0048"),
            STEP.format("1143-0001-0048"),
            "https://cdn11.bigcommerce.com/s-x56mtydx1w/images/stencil/original/products/251/1905/1120-0001-0048-Schematic__67434__44299.1701991428.png",
        ),
        approximated={
            "lengths": "hole rules measured on the 1-hole (48 mm) STEP of each series "
            "and repeated every 24 mm",
        },
        material="aluminium",
        finish="clear anodized",
    ).add(skus.channel_rows())
)

register_family(
    Family(
        vendor="gobilda",
        id="grid_plate",
        name="Grid Plates (1116 / 1117 / 1127)",
        cls=GoBildaGridPlate,
        category="Structure/Plates",
        sources=PATTERN_SOURCES + (skus.GRID_PLATES_URL,),
        approximated={
            "thickness_1116": f"{skus.ALUMINIUM_PLATE_T} mm: not stated per plate; the "
            "page's aluminium section gives 2.5 mm",
            "edge_margin": "4 mm: plate size = holes x 8 mm in every listed SKU",
        },
    ).add(skus.grid_plate_rows())
)

register_family(
    Family(
        vendor="gobilda",
        id="sonic_hub",
        name="Sonic Hub (1309)",
        cls=GoBildaSonicHub,
        category="Motion/Hubs",
        sources=PATTERN_SOURCES
        + tuple(v[2] for v in skus.SONIC_HUBS.values())
        + tuple(STEP.format(s) for s in skus.SONIC_HUBS)
        + (
            "https://cdn11.bigcommerce.com/s-x56mtydx1w/images/stencil/original/products/1222/6082/1309-0016-4008-Schematic__83182__94113.1701992743.png",
        ),
        approximated={
            "pinch_holes": "plain 4 mm holes through (real: tapped one side, "
            "counterbored the other)",
            "threads": "tapped holes drawn at the 3.3 mm tap drill",
        },
        **_ANODIZED,
    ).add(skus.hub_rows())
)

register_family(
    Family(
        vendor="gobilda",
        id="nema_mount",
        name="Face Tapped Stepper Motor Mount (1700)",
        cls=GoBildaNemaMount,
        category="Motion/Motor Mounts",
        sources=PATTERN_SOURCES
        + (
            skus.MOTOR_MOUNTS_URL,
            "https://www.gobilda.com/1700-series-face-tapped-stepper-motor-mount-nema-17/",
            STEP.format("1700-0016-0017"),
        ),
        approximated={
            "other_frames": "NEMA 8 / 11 / 14 use the measured NEMA 17 disc and arm "
            "section with their own bolt circle",
            "pockets": "8 mm blind pockets under the clocked holes not drawn",
            "nema23": "1700-0016-0023 listed by the vendor, not modelled",
        },
        **_ANODIZED,
    ).add(skus.nema_mount_rows())
)
