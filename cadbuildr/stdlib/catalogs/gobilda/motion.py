"""goBILDA motion and small-structure families.

* ``GoBildaYellowJacket`` — 5203 Yellow Jacket planetary gear motors: 36 mm
  gearbox, threaded 16 mm pattern on the output face (``face``), 8 mm REX
  output shaft (``shaft`` = ``Shaft(d=8)``, ``shaft_tip`` = ``ShaftEnd``).
  Frame: output face on ``z=0``, normal +Z; the body behind it (-Z).
* ``GoBildaRexShaft`` — 2106 stainless 8 mm REX shafts: along +Z from ``z=0``
  (``end_a``) to ``z=length`` (``end_b``); ``axis`` carries ``Shaft(d=8)``.
* ``GoBildaFlangedBearing`` — 1611 flanged ball bearings, 14 mm OD, 8 mm REX
  or round bore: ``flange`` (the flange's inner face, normal +Z into the
  hole) is a ``BearingFace`` that mates a channel's ``seat_*`` 14 mm hole;
  ``bore`` carries ``Bore(d=8)`` for a shaft.
* ``GoBildaSquareBeam`` — 1106 square beams: along X centred on the origin,
  a 4 mm hole every 8 mm on every face (``top_<i>``, ``bottom_<i>``,
  ``left_<i>``, ``right_<i>``: ``GoBildaPatternThru("1")``) and a threaded
  M4 end each side (``end_a`` / ``end_b``: ``GoBildaPatternTapped("1")``).
"""

from __future__ import annotations

from typing import ClassVar, Dict

from cadbuildr.foundation import (
    Circle,
    Extrusion,
    Hexagon,
    Part,
    Point,
    Rectangle,
    Sketch,
    make_anchor,
)
from cadbuildr.foundation.interfaces import Bore, BearingFace, Shaft, ShaftEnd
from cadbuildr.foundation.library import OneOf
from cadbuildr.stdlib._library import catalogs_part as part

from ..core import Family, SkuRow, register_family
from .parts import ALUMINIUM, STEP, _GoBildaPart, _polygon, _row_params, _solid
from .pattern import (
    GRID,
    HOLE_D,
    M4_TAP_D,
    SOURCES as PATTERN_SOURCES,
    BEARING_MODEL,
    GoBildaPatternTapped,
    GoBildaPatternThru,
    pattern_points,
)
from . import skus

__all__ = [
    "GoBildaFlangedBearing",
    "GoBildaRexShaft",
    "GoBildaSquareBeam",
    "GoBildaYellowJacket",
]

STEEL = "#9ea3a8"
MOTOR_BLACK = "#2a2c30"
GEARBOX = "#d8b43a"

#: REX: 7 mm across flats (published), 8 mm round tips.
REX_AF = 7.0
REX_R = 4.0


def rex_points(af: float = REX_AF, r: float = REX_R, arc_steps: int = 4):
    """The 8 mm REX section: a 7 mm A/F hexagon whose six corners are
    the 8 mm circle (polygon; ``arc_steps`` segments per round tip)."""
    import math

    half = math.acos((af / 2.0) / r)  # half angle of each flat seen from the centre
    pts = []
    for k in range(6):
        c = math.radians(60.0 * k)  # flat normal
        a0, a1 = c + half, c + math.radians(60.0) - half
        for i in range(arc_steps + 1):
            t = a0 + (a1 - a0) * i / arc_steps
            pts.append((r * math.cos(t), r * math.sin(t)))
    return pts


def annulus_halves(r_in: float, r_out: float, steps: int = 24):
    """Two closed half-rings that together make the annulus r_in..r_out."""
    import math

    out = []
    for k in (0, 1):
        a0 = math.pi * k
        arc_o = [
            (
                r_out * math.cos(a0 + math.pi * i / steps),
                r_out * math.sin(a0 + math.pi * i / steps),
            )
            for i in range(steps + 1)
        ]
        arc_i = [
            (
                r_in * math.cos(a0 + math.pi * i / steps),
                r_in * math.sin(a0 + math.pi * i / steps),
            )
            for i in range(steps, -1, -1)
        ]
        out.append(arc_o + arc_i)
    return out


# --------------------------------------------------------------------------- #
# 5203 Yellow Jacket planetary gear motors
# --------------------------------------------------------------------------- #

YJ_URL = "https://www.gobilda.com/yellow-jacket-planetary-gear-motors/"
#: sku -> (ratio, no-load rpm at 12 V) — published on the series page.
YELLOW_JACKETS = {
    "5203-2402-0001": (1.0, 6000),
    "5203-2402-0003": (3.7, 1620),
    "5203-2402-0005": (5.2, 1150),
    "5203-2402-0014": (13.7, 435),
    "5203-2402-0019": (19.2, 312),
    "5203-2402-0027": (26.9, 223),
    "5203-2402-0051": (50.9, 117),
    "5203-2402-0071": (71.2, 84),
    "5203-2402-0100": (99.5, 60),
    "5203-2402-0139": (139.0, 43),
    "5203-2402-0188": (188.0, 30),
}
#: Weights from the per-SKU spec sheets (g).
YJ_MASS_G = {
    "5203-2402-0001": 396.0, "5203-2402-0003": 396.0, "5203-2402-0005": 397.0,
    "5203-2402-0014": 442.0, "5203-2402-0019": 443.0, "5203-2402-0027": 443.0,
    "5203-2402-0051": 483.0, "5203-2402-0071": 486.0, "5203-2402-0100": 486.0,
    "5203-2402-0139": 486.0, "5203-2402-0188": 528.0,
}  # fmt: skip
#: Spec sheets (``/content/spec_sheets/<sku>_spec_sheet.pdf``): 36 mm gearbox,
#: 37.5 mm face, 74.8 mm motor + encoder, shaft 23.5 mm out of the face, M4 x 10
#: deep on the 16 mm and 24 mm squares; gearbox length from the face by
#: planetary stage count (0-1: 32.7, 2: 41.6, 3: 50.3, 4: 134.0 - 74.8 = 59.2).
GEARBOX_D = 36.0
FACE_D = 37.5
SHAFT_LENGTH = 23.5
MOTOR_LENGTH = 74.8  # 116.4 - 41.6 (the drawing labels it 75)
GEARBOX_LENGTH = {0: 32.7, 1: 32.7, 2: 41.6, 3: 50.3, 4: 59.2}
TAP_DEPTH = 10.0
#: Measured from 5203-2402-0019.zip (vendor STEP): the face block is a
#: 36 mm round with two flats 32.2 mm apart, 17.3 mm long; the motor can is
#: 35.6 mm for 56.65 mm behind the gearbox with a 37.5 mm label band from
#: 5.5 to 39.65 mm, then the 36.9 mm encoder cap (to the published 74.8 mm).
FACE_LENGTH = 17.3
FACE_FLATS = 32.2
MOTOR_D = 35.6
MOTOR_CAN_LENGTH = 56.65
BAND_D, BAND_FROM, BAND_TO = 37.5, 5.5, 39.65
ENCODER_D = 36.9


def _stages(ratio: float) -> int:
    """Planetary stages (3.7:1 and 5.2:1 per stage)."""
    if ratio <= 1.0:
        return 0
    n, r = 0, ratio
    while r > 1.01:
        r /= 5.2 if (r / 5.2) >= 0.69 else 3.7
        n += 1
        if n > 6:
            break
    return n


def yellow_jacket_rows():
    return [
        SkuRow(
            vendor="gobilda",
            family="yellow_jacket",
            sku=sku,
            title=f"5203 Series Yellow Jacket Planetary Gear Motor ({ratio:g}:1, {rpm} RPM)",
            params={"ratio": ratio, "rpm": rpm, "stages": _stages(ratio)},
            url=YJ_URL,
            mass_g=YJ_MASS_G.get(sku),
        )
        for sku, (ratio, rpm) in YELLOW_JACKETS.items()
    ]


YELLOW_JACKET_TABLE = skus.table(yellow_jacket_rows())


@part(
    category="goBILDA/Motors",
    name="goBILDA Yellow Jacket motor",
    standard="goBILDA 16 mm pattern",
    bom={"part_number": "{sku}"},
    configurations={
        "19.2:1 (312 RPM)": dict(sku="5203-2402-0019"),
        "50.9:1 (117 RPM)": dict(sku="5203-2402-0051"),
        "188:1 (30 RPM)": dict(sku="5203-2402-0188"),
    },
)
class GoBildaYellowJacket(_GoBildaPart, Part):
    """goBILDA 5203 Yellow Jacket planetary gear motor, 8 mm REX output shaft.

    Published (per-SKU spec sheet): 36 mm gearbox, 37.5 mm face, gearbox
    length per ratio (32.7 / 41.6 / 50.3 / 59.2 mm), 74.8 mm motor + encoder,
    8 mm REX shaft (7 mm A/F) 23.5 mm out of the face, M4 x 10 mm deep holes
    on the 16 mm and 24 mm squares, weights.

    Measured (5203-2402-0019 STEP): face block 36 mm with flats 32.2 mm
    apart x 17.3 mm, gearbox 36 mm, motor can 35.6 mm with the 37.5 mm label
    band, 36.9 mm encoder cap; REX shaft with round tips.

    Estimated: the face block length is taken as the same for every ratio
    (measured on the 19.2:1); side screws, connector and wires not modelled.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaYellowJacket

        GoBildaYellowJacket(sku="5203-2402-0019")

    Other interfaces (default inputs, mm): ``shaft_tip`` ShaftEnd at (0, 0,
    23.5), facing +Z.

    Args:
        sku: goBILDA part number; ratio and speed follow it.
        use_vendor_step: use the vendor STEP from your cache instead of the
            parametric model.
    """

    SKUS: ClassVar[dict] = YELLOW_JACKET_TABLE

    def __init__(
        self,
        sku: OneOf[YELLOW_JACKET_TABLE] = "5203-2402-0019",
        use_vendor_step: bool = False,
    ):
        p = _row_params(self.SKUS, sku, "GoBildaYellowJacket")
        gear_l = GEARBOX_LENGTH[int(p["stages"])]

        def build() -> None:
            def cyl(dia: float, z0: float, z1: float) -> None:
                self.add_operation(
                    Extrusion(Circle(Point(Sketch(self.xy()), 0, 0), dia / 2.0), z0, z1)
                )

            cyl(GEARBOX_D, -FACE_LENGTH, 0.0)
            flats = Sketch(self.xy())  # cut the face block down to its flats
            self.add_operation(
                Extrusion(
                    [
                        Rectangle.from_center_and_sides(
                            Point(flats, 0, sy * (FACE_FLATS / 2.0 + 5.0)),
                            GEARBOX_D + 2.0,
                            10.0,
                        )
                        for sy in (-1, 1)
                    ],
                    -FACE_LENGTH,
                    0.1,
                    cut=True,
                )
            )
            cyl(GEARBOX_D, -gear_l, -FACE_LENGTH)
            cyl(MOTOR_D, -gear_l - MOTOR_CAN_LENGTH, -gear_l)
            cyl(BAND_D, -gear_l - BAND_TO, -gear_l - BAND_FROM)
            cyl(ENCODER_D, -gear_l - MOTOR_LENGTH, -gear_l - MOTOR_CAN_LENGTH)
            taps = Sketch(self.xy())
            squares = [
                (sx * a, sy * a)
                for a in (8.0, 12.0)
                for sx in (-1, 1)
                for sy in (-1, 1)
            ]
            self.add_operation(
                Extrusion(
                    [Circle(Point(taps, x, y), M4_TAP_D / 2.0) for x, y in squares],
                    -TAP_DEPTH,
                    0.0,
                    cut=True,
                )
            )
            self.add_operation(
                Extrusion(
                    _polygon(Sketch(self.xy()), rex_points()),
                    0.0,
                    SHAFT_LENGTH,
                )
            )

        _solid(self, sku, use_vendor_step, build)
        self.sku, self.ratio, self.rpm = sku, float(p["ratio"]), int(p["rpm"])
        self.body_length = gear_l + MOTOR_LENGTH
        face = self.add_anchor(make_anchor("face", (0.0, 0.0, 0.0)))
        self.add_interface(GoBildaPatternTapped(pattern="16"), face)
        shaft = self.add_anchor(make_anchor("shaft", (0.0, 0.0, 0.0)))
        self.add_interface(Shaft(d=8.0), shaft)
        tip = self.add_anchor(make_anchor("shaft_tip", (0.0, 0.0, SHAFT_LENGTH)))
        self.add_interface(ShaftEnd(d=8.0), tip)
        self.add_anchor(make_anchor("back", (0.0, 0.0, -self.body_length), z_down=True))
        self.paint(GEARBOX)


# --------------------------------------------------------------------------- #
# 2106 REX shafts
# --------------------------------------------------------------------------- #

REX_SHAFT_URL = "https://www.gobilda.com/2106-series-8mm-rex-stainless-steel-shafting"
#: E-clip groove (2106-4008-0480 STEP).
CLIP_GROOVE_D, CLIP_GROOVE_AT, CLIP_GROOVE_W = 6.0, 3.2, 0.8
REX_SHAFT_LENGTHS = (
    24, 32, 40, 43, 48, 52, 54, 56, 64, 72, 80, 88, 96, 104, 112, 120,
    144, 168, 192, 216, 240, 264, 288, 312, 336, 384, 432, 624,
)  # fmt: skip


def rex_shaft_rows():
    return [
        SkuRow(
            vendor="gobilda",
            family="rex_shaft",
            sku=f"2106-4008-{n * 10:04d}",
            title=f"2106 Series 8mm REX Shaft ({n} mm)",
            params={"length": float(n)},
            url=REX_SHAFT_URL,
            mass_g=38.0 if n == 120 else None,
        )
        for n in REX_SHAFT_LENGTHS
    ]


REX_SHAFTS = skus.table(rex_shaft_rows())


@part(
    category="goBILDA/Shafts & Bearings",
    name="goBILDA 8mm REX shaft",
    standard="goBILDA 8mm REX",
    bom={"part_number": "{sku}"},
    configurations={
        "48 mm": dict(sku="2106-4008-0480"),
        "120 mm": dict(sku="2106-4008-1200"),
    },
)
class GoBildaRexShaft(_GoBildaPart, Part):
    """goBILDA 2106 stainless steel 8 mm REX shaft (7 mm flats, 8 mm tips).

    Published: lengths per SKU, 8 mm REX profile.

    Measured (2106-4008-0480 STEP): 8 mm round tips on the 7 mm A/F hexagon;
    one e-clip groove, 6 mm diameter, 0.8 mm wide, 3.2 mm from ``end_a``.

    Estimated: the 0.5 mm end chamfers are not drawn.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaRexShaft

        GoBildaRexShaft(sku="2106-4008-0480")

    Interfaces (default inputs, mm): ``axis`` Shaft at (0, 0, 0), facing +Z.

    Args:
        sku: goBILDA part number; the length follows it.
        use_vendor_step: use the vendor STEP from your cache instead of the
            parametric model.
    """

    SKUS: ClassVar[dict] = REX_SHAFTS

    def __init__(
        self,
        sku: OneOf[REX_SHAFTS] = "2106-4008-0960",
        use_vendor_step: bool = False,
    ):
        length = float(_row_params(self.SKUS, sku, "GoBildaRexShaft")["length"])

        def build() -> None:
            self.add_operation(
                Extrusion(_polygon(Sketch(self.xy()), rex_points()), length)
            )
            for half in annulus_halves(CLIP_GROOVE_D / 2.0, REX_R + 0.5):
                self.add_operation(
                    Extrusion(
                        _polygon(Sketch(self.xy()), half),
                        CLIP_GROOVE_AT,
                        CLIP_GROOVE_AT + CLIP_GROOVE_W,
                        cut=True,
                    )
                )

        _solid(self, sku, use_vendor_step, build)
        self.sku, self.length = sku, length
        self.add_anchor(make_anchor("end_a", (0.0, 0.0, 0.0), z_down=True))
        self.add_anchor(make_anchor("end_b", (0.0, 0.0, length)))
        axis = self.add_anchor(make_anchor("axis", (0.0, 0.0, 0.0)))
        self.add_interface(Shaft(d=8.0), axis)
        self.paint(STEEL)


# --------------------------------------------------------------------------- #
# 1611 flanged ball bearings
# --------------------------------------------------------------------------- #

FLANGED_BEARINGS = {
    "1611-0514-4008": (
        "rex",
        3.5,
        "https://www.gobilda.com/1611-series-flanged-ball-bearing-8mm-rex-id-x-14mm-od-5mm-thickness-2-pack/",
    ),
    "1611-0514-0008": (
        "round",
        3.0,
        "https://www.gobilda.com/1611-series-flanged-ball-bearing-8mm-id-x-14mm-od-5mm-thickness-2-pack/",
    ),
}
#: 1611 drawing: 14 mm OD, 5 mm overall, 15 mm x 1 mm flange, 12.5 mm
#: outer-race bore (the shield's outer edge), 7 mm A/F REX bore.
BEARING_OD = 14.0
BEARING_T = 5.0
FLANGE_D = 15.0
FLANGE_T = 1.0
OUTER_RACE_ID = 12.5
#: Measured (1611-0514-4008 STEP): inner race 9.85 mm, shields recessed
#: 0.3 mm, outer race bore 13.1 mm at the faces (shield edge 12.7 mm), a
#: 13.6 mm x 0.3 mm relief groove next to the flange.
INNER_RACE_OD = 9.85
SHIELD_RECESS = 0.3
SHIELD_OD = 12.7
RACE_BORE = 13.1
RELIEF_D, RELIEF_W = 13.6, 0.3


def flanged_bearing_rows():
    return [
        SkuRow(
            vendor="gobilda",
            family="flanged_bearing",
            sku=sku,
            title=f"1611 Series Flanged Ball Bearing (8mm {'REX ' if kind == 'rex' else ''}ID x 14mm OD, 5mm)",
            params={"bore": kind},
            url=url,
            mass_g=mass,
        )
        for sku, (kind, mass, url) in FLANGED_BEARINGS.items()
    ]


FLANGED_BEARING_TABLE = skus.table(flanged_bearing_rows())


@part(
    category="goBILDA/Shafts & Bearings",
    name="goBILDA flanged bearing",
    standard="goBILDA 14 mm hole",
    bom={"part_number": "{sku}"},
)
class GoBildaFlangedBearing(_GoBildaPart, Part):
    """goBILDA 1611 flanged ball bearing for the 14 mm pattern holes.

    Published (1611 drawing): 14 mm OD, 5 mm overall, 15 mm x 1 mm flange,
    12.5 mm outer-race bore, 8 mm REX (7 mm A/F) or round bore, weights.

    Modelled: outer race with its flange, inner race, and the shield annulus
    between them recessed on both faces.

    Measured (1611-0514-4008 STEP): 9.85 mm inner race, shields recessed
    0.3 mm between 12.7 and 9.85 mm, 13.1 mm race bore, 13.6 x 0.3 mm relief
    groove at the flange.

    Not modelled: balls and cage (hidden behind the shields), edge chamfers.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaFlangedBearing

        GoBildaFlangedBearing(sku="1611-0514-4008", use_vendor_step=False)

    Frame (default inputs, mm): ``flange`` BearingFace at (0, 0, 0), facing +Z;
    ``bore`` Bore at (0, 0, -1), facing +Z.

    Args:
        sku: goBILDA part number (8 mm REX or 8 mm round bore).
        use_vendor_step: use the vendor STEP from your cache instead of the
            parametric model.
    """

    SKUS: ClassVar[dict] = FLANGED_BEARING_TABLE

    def __init__(
        self,
        sku: OneOf[FLANGED_BEARING_TABLE] = "1611-0514-4008",
        use_vendor_step: bool = False,
    ):
        kind = _row_params(self.SKUS, sku, "GoBildaFlangedBearing")["bore"]

        z0, z1 = -FLANGE_T, BEARING_T - FLANGE_T

        def ring(r_out: float, r_in: float, a: float, b: float) -> None:
            self.add_operation(
                Extrusion(Circle(Point(Sketch(self.xy()), 0, 0), r_out), a, b)
            )
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), 0, 0), r_in),
                    a - 1.0,
                    b + 1.0,
                    cut=True,
                )
            )

        def build() -> None:
            # outer race + flange
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), 0, 0), BEARING_OD / 2.0), 0.0, z1
                )
            )
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), 0, 0), FLANGE_D / 2.0), z0, 0.0
                )
            )
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), 0, 0), RACE_BORE / 2.0),
                    z0 - 1.0,
                    z1 + 1.0,
                    cut=True,
                )
            )
            # shield annulus, recessed on both faces
            for half in annulus_halves(RELIEF_D / 2.0, BEARING_OD / 2.0 + 0.5):
                self.add_operation(
                    Extrusion(
                        _polygon(Sketch(self.xy()), half), 0.0, RELIEF_W, cut=True
                    )
                )
            ring(
                SHIELD_OD / 2.0,
                INNER_RACE_OD / 2.0,
                z0 + SHIELD_RECESS,
                z1 - SHIELD_RECESS,
            )
            # inner race with the bore
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), 0, 0), INNER_RACE_OD / 2.0), z0, z1
                )
            )
            c = Sketch(self.xy())
            hole = (
                _polygon(c, rex_points())
                if kind == "rex"
                else Circle(Point(c, 0, 0), 4.0)
            )
            self.add_operation(Extrusion(hole, z0 - 1.0, z1 + 1.0, cut=True))

        _solid(self, sku, use_vendor_step, build)
        self.sku, self.bore = sku, kind
        flange = self.add_anchor(make_anchor("flange", (0.0, 0.0, 0.0)))
        self.add_interface(BearingFace(model=BEARING_MODEL, d=8.0), flange)
        bore = self.add_anchor(make_anchor("bore", (0.0, 0.0, -FLANGE_T)))
        self.add_interface(Bore(d=8.0, fit=kind), bore)
        self.paint(STEEL)


# --------------------------------------------------------------------------- #
# 1106 square beams
# --------------------------------------------------------------------------- #

SQUARE_BEAM_URL = "https://www.gobilda.com/1106-series-square-beams"
SQUARE_BEAM_HOLES = (
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    11,
    12,
    13,
    15,
    17,
    19,
    21,
    23,
    29,
    33,
    35,
    41,
)
#: Not published: the section (the "8mm linear pattern" beam read as 8 x 8 mm).
BEAM_SIDE = 8.0
#: M4 end thread depth (1106-0005-0040 STEP).
BEAM_TAP_DEPTH = 10.4


def square_beam_rows():
    return [
        SkuRow(
            vendor="gobilda",
            family="square_beam",
            sku=f"1106-{n:04d}-{n * 8:04d}",
            title=f"1106 Series Square Beam ({n} hole, {n * 8} mm)",
            params={"holes": n, "length": float(n * 8)},
            url=SQUARE_BEAM_URL,
        )
        for n in SQUARE_BEAM_HOLES
    ]


SQUARE_BEAMS = skus.table(square_beam_rows())


@part(
    category="goBILDA/Beams",
    name="goBILDA square beam",
    standard="goBILDA 8 mm linear pattern",
    bom={"part_number": "{sku}"},
    configurations={
        "5 hole (40 mm)": dict(sku="1106-0005-0040"),
        "12 hole (96 mm)": dict(sku="1106-0012-0096"),
    },
)
class GoBildaSquareBeam(_GoBildaPart, Part):
    """goBILDA 1106 square beam: a hole every 8 mm through every face, M4-threaded ends.

    Published: hole counts, length = holes x 8 mm, thru holes every side,
    threaded ends.

    Measured (1106-0005-0040 STEP): 8 x 8 mm section, 4 mm holes every 8 mm
    from 4 mm in, M4 tapped 10.4 mm deep at each end (drawn at the 3.3 mm tap
    drill).

    Not modelled: the end chamfers, thread form.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaSquareBeam

        GoBildaSquareBeam(sku="1106-0005-0040")

    Interfaces (default inputs, mm): ``top_<n>`` GoBildaPatternThru (n = 0 to
    4), facing +Z; ``bottom_<n>`` GoBildaPatternThru (n = 0 to 4), facing -Z;
    ``left_<n>`` GoBildaPatternThru (n = 0 to 4), facing -Y; ``right_<n>``
    GoBildaPatternThru (n = 0 to 4), facing +Y; ``end_a`` GoBildaPatternTapped
    at (-20, 0, 0), facing -X; ``end_b`` GoBildaPatternTapped at (20, 0, 0),
    facing +X.

    Args:
        sku: goBILDA part number; hole count and length follow it.
        use_vendor_step: use the vendor STEP from your cache instead of the
            parametric model.
    """

    SKUS: ClassVar[dict] = SQUARE_BEAMS

    def __init__(
        self,
        sku: OneOf[SQUARE_BEAMS] = "1106-0005-0040",
        use_vendor_step: bool = False,
    ):
        p = _row_params(self.SKUS, sku, "GoBildaSquareBeam")
        n, length = int(p["holes"]), float(p["length"])
        h = BEAM_SIDE / 2.0
        xs = [-length / 2.0 + GRID / 2.0 + GRID * i for i in range(n)]

        def build() -> None:
            s = Sketch(self.yz())
            self.add_operation(
                Extrusion(
                    Rectangle.from_center_and_sides(
                        Point(s, 0, 0), BEAM_SIDE, BEAM_SIDE
                    ),
                    -length / 2.0,
                    length / 2.0,
                )
            )
            top = Sketch(self.xy())
            self.add_operation(
                Extrusion(
                    [Circle(Point(top, x, 0), HOLE_D / 2.0) for x in xs],
                    -h - 1.0,
                    h + 1.0,
                    cut=True,
                )
            )
            side = Sketch(self.xz())
            self.add_operation(
                Extrusion(
                    [Circle(Point(side, x, 0), HOLE_D / 2.0) for x in xs],
                    -h - 1.0,
                    h + 1.0,
                    cut=True,
                )
            )
            ends = Sketch(self.yz())
            self.add_operation(
                Extrusion(
                    Circle(Point(ends, 0, 0), M4_TAP_D / 2.0),
                    -length / 2.0 - 1.0,
                    -length / 2.0 + BEAM_TAP_DEPTH,
                    cut=True,
                )
            )
            ends_b = Sketch(self.yz())
            self.add_operation(
                Extrusion(
                    Circle(Point(ends_b, 0, 0), M4_TAP_D / 2.0),
                    length / 2.0 - BEAM_TAP_DEPTH,
                    length / 2.0 + 1.0,
                    cut=True,
                )
            )

        _solid(self, sku, use_vendor_step, build)
        self.sku, self.holes, self.length = sku, n, length
        faces = (
            ("top", (0.0, 0.0, h), (0.0, 0.0, 1.0)),
            ("bottom", (0.0, 0.0, -h), (0.0, 0.0, -1.0)),
            ("left", (0.0, -h, 0.0), (0.0, -1.0, 0.0)),
            ("right", (0.0, h, 0.0), (0.0, 1.0, 0.0)),
        )
        for name, (_, fy, fz), normal in faces:
            for i, x in enumerate(xs):
                a = self.add_anchor(
                    make_anchor(
                        f"{name}_{i}",
                        (x, fy, fz),
                        z_axis=normal,
                        x_axis=(1.0, 0.0, 0.0),
                    )
                )
                self.add_interface(GoBildaPatternThru(patterns="1"), a)
        for name, sx in (("end_a", -1.0), ("end_b", 1.0)):
            a = self.add_anchor(
                make_anchor(name, (sx * length / 2.0, 0.0, 0.0), z_axis=(sx, 0.0, 0.0))
            )
            self.add_interface(GoBildaPatternTapped(pattern="1"), a)
        self.paint(ALUMINIUM)


# --------------------------------------------------------------------------- #
# Families
# --------------------------------------------------------------------------- #

_ANODIZED = dict(material="aluminium", finish="clear anodized")

register_family(
    Family(
        vendor="gobilda",
        id="yellow_jacket",
        name="Yellow Jacket Planetary Gear Motor (5203)",
        cls=GoBildaYellowJacket,
        category="Motion/Motors",
        sources=PATTERN_SOURCES
        + (
            YJ_URL,
            STEP.format("5203-2402-0019"),
            "https://www.gobilda.com/5203-series-yellow-jacket-planetary-gear-motor-19-2-1-ratio-24mm-length-8mm-rex-shaft-312-rpm-3-3-5v-encoder/",
        )
        + tuple(
            f"https://www.gobilda.com/content/spec_sheets/{s}_spec_sheet.pdf"
            for s in YELLOW_JACKETS
        ),
        approximated={
            "face_block": "17.3 mm face block length measured on the 19.2:1 only",
            "details": "side screws, connector and wires not modelled",
            "stages": "planetary stage count inferred from the ratio (3.7:1 / 5.2:1 stages)",
        },
    ).add(yellow_jacket_rows())
)

register_family(
    Family(
        vendor="gobilda",
        id="rex_shaft",
        name="8mm REX Shaft (2106)",
        cls=GoBildaRexShaft,
        category="Motion/Shafts",
        sources=(REX_SHAFT_URL, STEP.format("2106-4008-0480")),
        approximated={
            "chamfers": "0.5 mm end chamfers not drawn",
        },
        material="stainless steel",
    ).add(rex_shaft_rows())
)

register_family(
    Family(
        vendor="gobilda",
        id="flanged_bearing",
        name="Flanged Ball Bearing (1611)",
        cls=GoBildaFlangedBearing,
        category="Motion/Bearings",
        sources=tuple(v[2] for v in FLANGED_BEARINGS.values())
        + (STEP.format("1611-0514-4008"),)
        + (
            "https://cdn11.bigcommerce.com/s-x56mtydx1w/images/stencil/original/products/1378/6743/1611-0514-4008-Schematic__41397__23889.1701992951.png",
        ),
        approximated={
            "balls": "balls and cage hidden behind the shields, not modelled",
            "chamfers": "edge chamfers not drawn",
        },
        material="high-carbon steel",
    ).add(flanged_bearing_rows())
)

register_family(
    Family(
        vendor="gobilda",
        id="square_beam",
        name="Square Beam (1106)",
        cls=GoBildaSquareBeam,
        category="Structure/Beams",
        sources=PATTERN_SOURCES + (SQUARE_BEAM_URL, STEP.format("1106-0005-0040")),
        approximated={
            "chamfers": "end chamfers and thread form not drawn",
            "lengths": "hole and thread rules measured on the 5-hole STEP, repeated",
        },
        **_ANODIZED,
    ).add(square_beam_rows())
)
