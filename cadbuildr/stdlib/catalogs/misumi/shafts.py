"""Misumi straight linear shafts (SFJ / SSFJ / PSFJ / PSSFJ / PSFG).

Grammar (Misumi Economy Series catalogue, linear shafts page): part number =
``[E-]<Type><D>-<L>``, ``D`` in mm from the published list, ``L`` in mm in
1 mm steps. Published restrictions: D 3 / 4 / 5 are not available as PSFG;
D 35 / 40 / 50 only as PSFJ. Ordering example from the page: ``E-PSFJ6-20``.

Frame: shaft axis along +Z from ``z=0`` (``end_a``) to ``z=L`` (``end_b``).
Interfaces follow cadbuildr-stdlib's ``SmoothRod``: ``RodEnd(d)`` on both
ends (into a ``RodHole`` support), ``RodAxis(d)`` on ``axis`` (an LMxUU
``BearingFace`` slides on it).
"""

from __future__ import annotations

import re
from typing import Optional

from cadbuildr.foundation import Circle, Extrusion, Part, Point, Sketch, make_anchor
from cadbuildr.foundation.interfaces import RodAxis, RodEnd
from cadbuildr.stdlib._library import catalogs_part as part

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
    "LINEAR_SHAFT_D",
    "LINEAR_SHAFT_TYPES",
    "MisumiLinearShaft",
    "parse_linear_shaft",
]

VENDOR = register_vendor(
    Vendor(
        id="misumi",
        name="MISUMI",
        homepage="https://us.misumi-ec.com",
        data_policy=(
            "Part-number grammar and published size lists only (source page per "
            "family). Never stored: prices, lead times, copy, images, CAD files."
        ),
        licensing="cadbuildr/stdlib/catalogs/misumi/LICENSING.md",
        step="none",
        notes="configured part numbers are parsed; no SKU list is kept",
    )
)

SOURCE = (
    "https://th.c.misumi-ec.com/book/THA_EconomySeries_e-catalog2025/files/"
    "basic-html/page432.html"
)
LINEAR_SHAFT_TYPES = ("SFJ", "SSFJ", "PSFJ", "PSSFJ", "PSFG")
LINEAR_SHAFT_D = (3, 4, 5, 6, 8, 10, 12, 13, 15, 16, 20, 25, 30, 35, 40, 50)
#: Per-D length limits are on the page as an image; we only enforce the
#: overall published span (see the family's approximated).
L_MIN, L_MAX = 10, 1500

_GRAMMAR = re.compile(r"^(E-)?(SFJ|SSFJ|PSFJ|PSSFJ|PSFG)(\d+(?:\.\d+)?)-(\d+)$")


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", str(text)).upper()


def parse_linear_shaft(part_number: str) -> Optional[SkuRow]:
    """The row of a Misumi straight linear shaft number, ``None`` when the
    text is not one; raises ``ValueError`` for a shaft number outside the
    published options (wrong D, D not offered in that type, L out of range)."""
    m = _GRAMMAR.match(_norm(part_number))
    if not m:
        return None
    eco, kind, d_text, l_text = m.groups()
    d, length = float(d_text), int(l_text)
    sku = f"{eco or ''}{kind}{d_text}-{length}"
    if d not in LINEAR_SHAFT_D:
        raise ValueError(
            f"Misumi {sku}: D={d_text} is not a published diameter {list(LINEAR_SHAFT_D)}"
        )
    if kind == "PSFG" and d in (3, 4, 5):
        raise ValueError(f"Misumi {sku}: D 3, 4 and 5 are not available as PSFG")
    if d in (35, 40, 50) and kind != "PSFJ":
        raise ValueError(f"Misumi {sku}: D 35, 40 and 50 are available only as PSFJ")
    if not L_MIN <= length <= L_MAX:
        raise ValueError(f"Misumi {sku}: L={length} outside {L_MIN}..{L_MAX} mm")
    return SkuRow(
        vendor="misumi",
        family="linear_shaft",
        sku=sku,
        title=f"Linear shaft {kind} D{d:g} L{length}",
        params={"type": kind, "d": d, "length": float(length), "economy": bool(eco)},
        url=SOURCE,
    )


@part(
    category="Misumi/Linear shafts",
    name="Misumi linear shaft",
    standard="Misumi part number",
    bom={"part_number": "{part_number}"},
    configurations={
        "PSFJ8-150": dict(part_number="PSFJ8-150"),
        "SFJ12-300": dict(part_number="SFJ12-300"),
    },
)
class MisumiLinearShaft(Part):
    """Misumi straight linear shaft from its part number (Type + D - L).

    Example::

        from cadbuildr.stdlib.catalogs import MisumiLinearShaft

        MisumiLinearShaft(part_number="PSFJ8-150")

    Interfaces (default inputs, mm): ``end_a`` RodEnd at (0, 0, 0), facing -Z;
    ``end_b`` RodEnd at (0, 0, 150), facing +Z; ``axis`` RodAxis at (0, 0, 0),
    facing +Z.

    Args:
        part_number: Misumi part number, e.g. PSFJ8-150 (D 8 mm, L 150 mm).
    """

    def __init__(self, part_number: str = "PSFJ8-150"):
        row = parse_linear_shaft(part_number)
        if row is None:
            raise ValueError(
                f"{part_number!r} is not a Misumi straight linear shaft number "
                f"(<Type><D>-<L>, Type one of {list(LINEAR_SHAFT_TYPES)}, e.g. PSFJ8-150)"
            )
        d, length = row.params["d"], row.params["length"]
        self.add_operation(
            Extrusion(Circle(Point(Sketch(self.xy()), 0, 0), d / 2.0), length)
        )
        self.part_number, self.sku, self.diameter, self.length = (
            row.sku,
            row.sku,
            d,
            length,
        )
        end_a = self.add_anchor(make_anchor("end_a", (0.0, 0.0, 0.0), z_down=True))
        end_b = self.add_anchor(make_anchor("end_b", (0.0, 0.0, length)))
        for end in (end_a, end_b):
            self.add_interface(RodEnd(d=d), end)
        axis = self.add_anchor(make_anchor("axis", (0.0, 0.0, 0.0)))
        self.add_interface(RodAxis(d=d), axis)
        self.paint("#b8bcc2")

    def __bom__(self):
        return bom_for(lookup(f"misumi:{self.sku}"))


register_family(
    Family(
        vendor="misumi",
        id="linear_shaft",
        name="Linear shafts, straight (SFJ / SSFJ / PSFJ / PSSFJ / PSFG)",
        cls=MisumiLinearShaft,
        category="Motion/Shafts",
        sources=(SOURCE,),
        approximated={
            "length_limits": f"{L_MIN}..{L_MAX} mm for every D: the per-D limits are "
            "printed as an image on the source page",
            "chamfers": "end chamfers not modelled",
            "material": "not recorded (type letters are not decoded)",
        },
        parse=parse_linear_shaft,
        build=lambda row: MisumiLinearShaft(part_number=row.sku),
        grammar="[E-]<SFJ|SSFJ|PSFJ|PSSFJ|PSFG><D>-<L>  (D mm from the list, L mm)",
        examples=("PSFJ8-150", "E-SFJ12-300", "PSFG20-500"),
    )
)
