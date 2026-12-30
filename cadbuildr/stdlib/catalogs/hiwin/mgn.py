"""HIWIN MGN miniature linear guideways: rails, blocks and rail + block sets.

Dimensions: HIWIN "MG Series" catalogue, table "Dimensions for MGN/MGW Series
(1) MGN-C / MGN-H" (H, H1, N, W, B, C, L1, L, M x l, WR, HR, D, h, d, P, E,
rail bolt). Model codes: the same catalogue's ordering grammar —
``MGN 12 C E 2 R1600 E Z1 P M`` (non-interchangeable set: size, block type
C/H, special block, blocks per rail, rail length, special rail, preload,
precision, material), ``MGN 12 C E Z1 P M`` (interchangeable block),
``MGN R 12 R1000 E P M`` (interchangeable rail). Options after the geometry
codes are kept in the part number and ignored by the geometry.

Frames (mm):

* ``HiwinMgnRail`` — along X centred on the origin, bottom on ``z=0``, top
  on ``z=HR``. ``track`` (rail-top centre, z along +X, x up) is a
  ``HiwinRailTrack``; ``bottom`` (-Z) a ``PlaneFace``; ``end_a`` / ``end_b``.
* ``HiwinMgnBlock`` — origin on the rail-top centre it rides on; ``seat``
  (same axes as ``track``) is a ``HiwinBlockSeat``; ``top`` (+Z, the
  mounting face) a ``PlaneFace``.

``connect(block.interface("seat"), rail.interface("track"), offset=x)`` is a
slider joint along the rail.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

from cadbuildr.foundation import (
    Assembly,
    Circle,
    Extrusion,
    Part,
    Point,
    Rectangle,
    Sketch,
    make_anchor,
)
from cadbuildr.foundation.interfaces import Interface, PlaneFace, mate_rule
from cadbuildr.stdlib._library import (
    catalogs_assembly as assembly,
    catalogs_part as part,
)

from ..core import (
    Family,
    SkuRow,
    Vendor,
    bom_for,
    lookup,
    register_family,
    register_vendor,
)

__all__ = [
    "MGN",
    "HiwinBlockSeat",
    "HiwinLinearGuide",
    "HiwinMgnBlock",
    "HiwinMgnRail",
    "HiwinRailTrack",
    "parse_mgn",
]

VENDOR = register_vendor(
    Vendor(
        id="hiwin",
        name="HIWIN",
        homepage="https://www.hiwin.com",
        data_policy=(
            "Dimensions from the public MG series catalogue table and the published "
            "model-code grammar. Never stored: prices, copy, images, CAD files."
        ),
        licensing="cadbuildr/stdlib/catalogs/hiwin/LICENSING.md",
        step="user-download",
        notes="model codes are parsed; no SKU list is kept",
    )
)

SOURCE = "https://s3.amazonaws.com/www.motionusa.com/hiwin/2025/MG%20Series-2025.pdf"

#: size -> MGN-C / MGN-H dimensions (mm). C / L1 / L are (C block, H block);
#: tap = (block top thread d, depth); rail bolt = (d, length).
MGN: Dict[int, Dict[str, Any]] = {
    7: dict(H=8.0, H1=1.5, N=5.0, W=17.0, B=12.0, C=(8.0, 13.0), L1=(13.5, 21.8),
            L=(22.5, 30.8), tap=(2.0, 2.5), WR=7.0, HR=4.8, D=4.2, h=2.3, d=2.4,
            P=15.0, E=5.0, bolt=(2.0, 6.0)),
    9: dict(H=10.0, H1=2.0, N=5.5, W=20.0, B=15.0, C=(10.0, 16.0), L1=(18.9, 29.9),
            L=(28.9, 39.9), tap=(3.0, 3.0), WR=9.0, HR=6.5, D=6.0, h=3.5, d=3.5,
            P=20.0, E=7.5, bolt=(3.0, 8.0)),
    12: dict(H=13.0, H1=3.0, N=7.5, W=27.0, B=20.0, C=(15.0, 20.0), L1=(21.7, 32.4),
             L=(34.7, 45.4), tap=(3.0, 3.5), WR=12.0, HR=8.0, D=6.0, h=4.5, d=3.5,
             P=25.0, E=10.0, bolt=(3.0, 8.0)),
    15: dict(H=16.0, H1=4.0, N=8.5, W=32.0, B=25.0, C=(20.0, 25.0), L1=(26.7, 43.4),
             L=(42.1, 58.8), tap=(3.0, 4.0), WR=15.0, HR=10.0, D=6.0, h=4.5, d=3.5,
             P=40.0, E=15.0, bolt=(3.0, 10.0)),
}  # fmt: skip
#: Rail section details the dimension table does not give (Estimated):
#: ball diameter (gothic-arch groove radius = 0.52 x ball), groove centre
#: depth below the rail top, top-edge chamfer.
BALL_D = {7: 1.2, 9: 1.6, 12: 2.0, 15: 2.4}
GROOVE_DEPTH = {7: 1.4, 9: 1.8, 12: 2.3, 15: 2.8}
RAIL_CHAMFER = 0.3
#: Rail length span we accept (the catalogue's per-size maxima are 1000-2000 mm).
RAIL_MIN, RAIL_MAX = 40, 2000

STEEL = "#aeb3b8"
BLOCK = "#5d636b"


class HiwinRailTrack(Interface):
    """Top of a HIWIN MGN rail (z along the rail, x up); ``size`` = 7/9/12/15."""

    PARAMS = ("size",)
    ROLE = "female"


class HiwinBlockSeat(Interface):
    """Where an MGN block rides its rail (same axes as the rail track)."""

    PARAMS = ("size",)
    ROLE = "male"


@mate_rule(HiwinBlockSeat, HiwinRailTrack, joint="slider", flip=False, equal=["size"])
def block_on_rail(seat, track, ctx):
    """An MGN block slides along its rail (offset along the rail)."""
    return None


# --------------------------------------------------------------------------- #
# Grammar
# --------------------------------------------------------------------------- #

_SIZES = "|".join(str(s) for s in sorted(MGN, reverse=True))
_OPTS = r"(?P<opts>(?:E)?(?:ZF|Z0|Z1)?(?:[CHP])?(?:M|HC|NC)?(?:II|III)?)"
_RAIL = re.compile(rf"^MGNR(?P<size>{_SIZES})R(?P<length>\d+){_OPTS}$")
_BLOCK = re.compile(rf"^MGN(?P<size>{_SIZES})(?P<type>[CH])(?P<special>E?){_OPTS}$")
_SET = re.compile(
    rf"^MGN(?P<size>{_SIZES})(?P<type>[CH])(?P<special>E?)(?P<blocks>[1-9])"
    rf"R(?P<length>\d+){_OPTS}$"
)


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", str(text).split("+", 1)[0]).upper()


def _rail_length(code: str, length: int) -> float:
    if not RAIL_MIN <= length <= RAIL_MAX:
        raise ValueError(
            f"HIWIN {code}: rail length {length} outside {RAIL_MIN}..{RAIL_MAX} mm"
        )
    return float(length)


def parse_mgn(model_code: str) -> Optional[SkuRow]:
    """The row of a HIWIN MGN model code (rail, block or set), ``None`` when
    the text is not one."""
    code = _norm(model_code)
    m = _RAIL.match(code)
    if m:
        size = int(m["size"])
        length = _rail_length(code, int(m["length"]))
        return SkuRow(
            "hiwin",
            "mgn_rail",
            code,
            f"MGN{size} rail, {length:g} mm",
            {"size": size, "length": length},
            SOURCE,
        )
    m = _SET.match(code)
    if m:
        size, blocks = int(m["size"]), int(m["blocks"])
        length = _rail_length(code, int(m["length"]))
        return SkuRow(
            "hiwin",
            "mgn_set",
            code,
            f"MGN{size}{m['type']} guideway, {blocks} block(s) on a {length:g} mm rail",
            {"size": size, "block": m["type"], "blocks": blocks, "length": length},
            SOURCE,
        )
    m = _BLOCK.match(code)
    if m:
        size = int(m["size"])
        kind = "standard" if m["type"] == "C" else "long"
        return SkuRow(
            "hiwin",
            "mgn_block",
            code,
            f"MGN{size}{m['type']} block ({kind})",
            {"size": size, "block": m["type"]},
            SOURCE,
        )
    return None


def _row(code: str, family: str) -> SkuRow:
    row = parse_mgn(code)
    if row is None or row.family != family:
        what = {
            "mgn_rail": "rail (MGNR12R250)",
            "mgn_block": "block (MGN12H)",
            "mgn_set": "set (MGN12H2R400)",
        }[family]
        raise ValueError(f"{code!r} is not a HIWIN MGN {what} model code")
    return row


class _HiwinPart:
    def __bom__(self) -> Dict[str, Any]:
        return bom_for(lookup(f"hiwin:{self.sku}"))


# --------------------------------------------------------------------------- #
# Rail and block
# --------------------------------------------------------------------------- #


@part(
    category="HIWIN/Linear guides",
    name="HIWIN MGN rail",
    standard="HIWIN MGN",
    bom={"part_number": "{model_code}"},
    configurations={
        "MGNR12, 250 mm": dict(model_code="MGNR12R250"),
        "MGNR9, 150 mm": dict(model_code="MGNR9R150"),
        "MGNR15, 500 mm": dict(model_code="MGNR15R500"),
    },
)
class HiwinMgnRail(_HiwinPart, Part):
    """HIWIN MGN miniature guideway rail from its model code.

    Published (MG catalogue table): WR, HR, counterbore D x h, hole d, pitch P,
    end distance E.

    Section: the rectangle WR x HR with 0.3 mm top chamfers and one
    gothic-arch ball groove per side (two arcs of radius 0.52 x ball, offset
    so they meet at the ball contact angle).

    Estimated: ball size and groove depth (the table does not give them),
    chamfer; holes start E from end_a; lengths 40..2000 mm accepted.

    Note: ``cadbuildr.stdlib``'s ``LinearRail`` draws its own MGN section
    (and gives MGN15 h = 5.3 where this table gives 4.5).

    Example::

        from cadbuildr.stdlib.catalogs import HiwinMgnRail

        HiwinMgnRail(model_code="MGNR12R250")

    Interfaces (default inputs, mm): ``track`` HiwinRailTrack at (0, 0, 8),
    facing +X; ``bottom`` PlaneFace at (0, 0, 0), facing -Z.

    Args:
        model_code: HIWIN rail code MGNR<size>R<length mm>, e.g. MGNR12R250.
    """

    def __init__(self, model_code: str = "MGNR12R250"):
        row = _row(model_code, "mgn_rail")
        size, length = row.params["size"], row.params["length"]
        g = MGN[size]
        wr, hr = g["WR"], g["HR"]
        s = Sketch(self.yz())  # local x -> Y, local y -> Z
        c, hw = RAIL_CHAMFER, wr / 2.0
        outline = [
            (-hw, 0.0),
            (hw, 0.0),
            (hw, hr - c),
            (hw - c, hr),
            (-hw + c, hr),
            (-hw, hr - c),
        ]
        s.pencil.move_to(*outline[0])
        for y, z in outline[1:]:
            s.pencil.line_to(y, z)
        self.add_operation(Extrusion(s.pencil.close(), -length / 2.0, length / 2.0))
        # gothic-arch grooves: two overlapping arcs per side, centres offset
        # +-0.2 x ball along the side so the groove is pointed, not round
        rb = 0.52 * BALL_D[size]
        zg = hr - GROOVE_DEPTH[size]
        off = 0.2 * BALL_D[size]
        for sy in (-1.0, 1.0):
            for dz in (-off / 2.0, off / 2.0):
                gs = Sketch(self.yz())
                self.add_operation(
                    Extrusion(
                        Circle(Point(gs, sy * (hw + rb * 0.35), zg + dz), rb),
                        -length / 2.0 - 1.0,
                        length / 2.0 + 1.0,
                        cut=True,
                    )
                )
        n = int((length - 2 * g["E"]) // g["P"]) + 1 if length >= 2 * g["E"] else 0
        xs = [-length / 2.0 + g["E"] + i * g["P"] for i in range(n)]
        if xs:
            cb = Sketch(self.xy())
            self.add_operation(
                Extrusion(
                    [Circle(Point(cb, x, 0), g["D"] / 2.0) for x in xs],
                    hr - g["h"],
                    hr + 1.0,
                    cut=True,
                )
            )
            th = Sketch(self.xy())
            self.add_operation(
                Extrusion(
                    [Circle(Point(th, x, 0), g["d"] / 2.0) for x in xs],
                    -1.0,
                    hr,
                    cut=True,
                )
            )
        self.model_code = self.sku = row.sku
        self.size, self.length, self.holes = size, length, len(xs)
        track = self.add_anchor(
            make_anchor(
                "track", (0.0, 0.0, hr), z_axis=(1.0, 0.0, 0.0), x_axis=(0.0, 0.0, 1.0)
            )
        )
        self.add_interface(HiwinRailTrack(size=size), track)
        bottom = self.add_anchor(make_anchor("bottom", (0.0, 0.0, 0.0), z_down=True))
        self.add_interface(PlaneFace(name=f"MGNR{size} bottom"), bottom)
        self.add_anchor(
            make_anchor(
                "end_a", (-length / 2.0, 0.0, hr / 2.0), z_axis=(-1.0, 0.0, 0.0)
            )
        )
        self.add_anchor(
            make_anchor("end_b", (length / 2.0, 0.0, hr / 2.0), z_axis=(1.0, 0.0, 0.0))
        )
        self.paint(STEEL)


@part(
    category="HIWIN/Linear guides",
    name="HIWIN MGN block",
    standard="HIWIN MGN",
    bom={"part_number": "{model_code}"},
    configurations={
        "MGN12H": dict(model_code="MGN12H"),
        "MGN12C": dict(model_code="MGN12C"),
        "MGN9H": dict(model_code="MGN9H"),
    },
)
class HiwinMgnBlock(_HiwinPart, Part):
    """HIWIN MGN miniature guideway block from its model code.

    Published (MG catalogue table): H, H1, W, B, C, L1, L, thread size and depth.

    Estimated: end caps 1 mm narrower than the body; tapped holes drawn at
    0.8 x thread diameter; the rail slot is rectangular (no ball grooves).

    Example::

        from cadbuildr.stdlib.catalogs import HiwinMgnBlock

        HiwinMgnBlock(model_code="MGN12H")

    Interfaces (default inputs, mm): ``seat`` HiwinBlockSeat at (0, 0, 0),
    facing +X; ``top`` PlaneFace at (0, 0, 5), facing +Z.

    Args:
        model_code: HIWIN block code MGN<size><C|H>[options], e.g. MGN12H or MGN12CZ1P.
    """

    def __init__(self, model_code: str = "MGN12H"):
        row = _row(model_code, "mgn_block")
        size, kind = row.params["size"], row.params["block"]
        g = MGN[size]
        i = 0 if kind == "C" else 1
        length, body, c = g["L"][i], g["L1"][i], g["C"][i]
        z0, z1 = g["H1"] - g["HR"], g["H"] - g["HR"]
        cap_w = g["W"] - 1.0
        s = Sketch(self.yz())
        self.add_operation(
            Extrusion(
                Rectangle.from_center_and_sides(
                    Point(s, 0, (z0 + z1) / 2.0), g["W"], z1 - z0
                ),
                -body / 2.0,
                body / 2.0,
            )
        )
        caps = Sketch(self.yz())
        cap = Rectangle.from_center_and_sides(
            Point(caps, 0, (z0 + z1) / 2.0 - 0.25), cap_w, z1 - z0 - 0.5
        )
        self.add_operation(Extrusion(cap, body / 2.0, length / 2.0))
        cap2 = Rectangle.from_center_and_sides(
            Point(Sketch(self.yz()), 0, (z0 + z1) / 2.0 - 0.25), cap_w, z1 - z0 - 0.5
        )
        self.add_operation(Extrusion(cap2, -length / 2.0, -body / 2.0))
        slot = Rectangle.from_center_and_sides(
            Point(Sketch(self.yz()), 0, (z0 - 0.5) / 2.0), g["WR"] + 0.4, -z0 + 0.5
        )
        self.add_operation(
            Extrusion(slot, -length / 2.0 - 1.0, length / 2.0 + 1.0, cut=True)
        )
        tap_d, tap_l = g["tap"]
        taps = Sketch(self.xy())
        self.add_operation(
            Extrusion(
                [
                    Circle(Point(taps, sx * c / 2.0, sy * g["B"] / 2.0), tap_d * 0.4)
                    for sx in (-1, 1)
                    for sy in (-1, 1)
                ],
                z1 - tap_l,
                z1 + 1.0,
                cut=True,
            )
        )
        self.model_code = self.sku = row.sku
        self.size, self.block, self.length = size, kind, length
        seat = self.add_anchor(
            make_anchor(
                "seat", (0.0, 0.0, 0.0), z_axis=(1.0, 0.0, 0.0), x_axis=(0.0, 0.0, 1.0)
            )
        )
        self.add_interface(HiwinBlockSeat(size=size), seat)
        top = self.add_anchor(make_anchor("top", (0.0, 0.0, z1)))
        self.add_interface(PlaneFace(name=f"MGN{size}{kind} top"), top)
        self.paint(BLOCK)


@assembly(
    category="HIWIN/Linear guides",
    name="HIWIN MGN guideway set",
    configurations={
        "MGN12H, 2 blocks, 400 mm": dict(model_code="MGN12H2R400"),
        "MGN9C, 1 block, 200 mm": dict(model_code="MGN9C1R200"),
    },
)
class HiwinLinearGuide(_HiwinPart, Assembly):
    """HIWIN MGN rail + blocks from a non-interchangeable model code.

    Example::

        from cadbuildr.stdlib.catalogs import HiwinLinearGuide

        HiwinLinearGuide(model_code="MGN12H2R400")

    Args:
        model_code: HIWIN set code MGN<size><C|H><blocks>R<length>, e.g. MGN12H2R400.
        travel: where the block group sits along the rail (0 = centred) (mm).
    """

    def __init__(self, model_code: str = "MGN12H2R400", travel: float = 0.0):
        row = _row(model_code, "mgn_set")
        p = row.params
        size, kind, n, length = p["size"], p["block"], p["blocks"], p["length"]
        rail = HiwinMgnRail(model_code=f"MGNR{size}R{int(length)}")
        self.ground(rail)
        block_l = MGN[size]["L"][0 if kind == "C" else 1]
        gap = block_l + 5.0
        if n * gap - 5.0 > length:
            raise ValueError(
                f"HIWIN {row.sku}: {n} blocks do not fit on a {length:g} mm rail"
            )
        for i in range(n):
            b = HiwinMgnBlock(model_code=f"MGN{size}{kind}")
            offset = travel + (i - (n - 1) / 2.0) * gap
            self.connect(b.interface("seat"), rail.interface("track"), offset=offset)
        self.model_code = self.sku = row.sku


_APPROX = {
    "end_caps": "end seal / cap outline drawn 1 mm narrower than the block body",
    "block_taps": "tapped holes drawn at 0.8 x thread diameter",
    "rail_holes": "first hole E from end_a, then every P (the far-end distance is what remains)",
    "rail_length": f"{RAIL_MIN}..{RAIL_MAX} mm accepted for every size (catalogue maxima vary)",
    "rail_grooves": "ball size, groove depth and 0.3 mm top chamfer (not in the table)",
    "block_slot": "the block's rail slot is rectangular (no lips / return grooves)",
}

for fam_id, name, cls, examples, build in (
    ("mgn_rail", "MGN rail", HiwinMgnRail, ("MGNR12R250", "MGNR9R150"),
     lambda row: HiwinMgnRail(model_code=row.sku)),
    ("mgn_block", "MGN block (C / H)", HiwinMgnBlock, ("MGN12H", "MGN9CZ1P"),
     lambda row: HiwinMgnBlock(model_code=row.sku)),
    ("mgn_set", "MGN guideway set", HiwinLinearGuide, ("MGN12H2R400", "MGN7C1R100"),
     lambda row: HiwinLinearGuide(model_code=row.sku)),
):  # fmt: skip
    register_family(
        Family(
            vendor="hiwin",
            id=fam_id,
            name=name,
            cls=cls,
            category="Motion/Linear guides",
            sources=(SOURCE,),
            approximated=_APPROX,
            material="carbon steel (M: stainless)",
            parse=lambda code, _fam=fam_id: (
                r if (r := parse_mgn(code)) is not None and r.family == _fam else None
            ),
            build=build,
            grammar={
                "mgn_rail": "MGNR<7|9|12|15>R<length mm>[E][C|H|P][M]",
                "mgn_block": "MGN<7|9|12|15><C|H>[E][ZF|Z0|Z1][C|H|P][M|HC|NC]",
                "mgn_set": "MGN<size><C|H>[E]<blocks>R<length mm>[E][ZF|Z0|Z1][C|H|P][M]",
            }[fam_id],
            examples=examples,
        )
    )
