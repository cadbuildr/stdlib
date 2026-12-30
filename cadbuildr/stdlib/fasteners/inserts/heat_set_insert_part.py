"""Heat-set threaded inserts for 3D-printed parts (brass, knurled).

Melted into a printed pocket, an insert gives plastic a reusable metal
thread. Built along +Z from the bottom (z=0) to the top face (z=``length``),
which sits flush with the part face. Place it with
:func:`cadbuildr.stdlib.fasteners.connect_heat_set_insert` — it seats the
insert on a face anchor and cuts the pocket in one call.
"""

from __future__ import annotations

from typing import ClassVar, Literal

from cadbuildr.foundation import Part, make_anchor
from cadbuildr.foundation.interfaces import ScrewHole
from cadbuildr.foundation.library import OneOf, part
from cadbuildr.stdlib.common import (
    BRASS,
    ISO_COARSE_PITCH,
    add_axial_anchors,
    add_internal_thread,
    lathe_revolve,
    nominal_diameter,
    require_option,
)
from cadbuildr.stdlib.interfaces import InsertBody
from cadbuildr.stdlib.standards.inserts import HEAT_SET_INSERTS


@part(
    category="Fasteners/Threaded Inserts",
    name="Heat-Set Insert (brass)",
    standard="CNC Kitchen chart · M2 – M6",
    description="Knurled brass insert melted into a 3D-printed pocket to give plastic a metal thread; sits flush with the face.",
    inputs={"with_thread": {"label": "Modeled thread"}},
    catalog_id="heat-set-insert",
    featured=True,
    example={"size": "M3"},
)
class HeatSetInsert(Part):
    """Knurled brass insert melted into a 3D-printed pocket to give plastic a
    metal thread; sits flush with the face.

    Example::

        from cadbuildr.stdlib.fasteners import HeatSetInsert

        HeatSetInsert(size="M3", with_thread=False, variant="standard")

    Interfaces (default inputs, mm): ``seat`` InsertBody at (0, 0, 5.7), facing
    +Z; ``top`` ScrewHole at (0, 0, 5.7), facing +Z.
    """

    # od = outer (knurl) diameter, l = length, hole = pocket diameter in
    # printed plastic: the default-vendor (CNC Kitchen [S42]) standard rows of
    # cadbuildr.stdlib.standards.inserts, the one insert table.
    TABLE: ClassVar[dict[str, dict[str, float]]] = {
        size: {
            "od": row["standard"][2],
            "l": row["standard"][1],
            "hole": row["standard"][0],
        }
        for size, row in HEAT_SET_INSERTS.items()
        if size in ("M2", "M2.5", "M3", "M4", "M5", "M6")
    }

    def __init__(
        self,
        size: OneOf[TABLE] = "M3",
        with_thread: bool = False,
        variant: Literal["standard", "short", "voron"] = "standard",
    ):
        """Args:
        size: thread of the insert (knurl diameter, length and pocket from ``TABLE``).
        with_thread: model the internal thread (off by default: tiny, slow).
        variant: row of the insert chart: ``short`` (M3 to M6), or ``voron``
            (M3 x 4 mm, 5 mm outside, the insert of Voron printers).
        """
        require_option(self.TABLE, size, what="size", owner="HeatSetInsert")
        row = HEAT_SET_INSERTS[size]
        hole, length, od = require_option(
            row, variant, what=f"{size} variant", owner="HeatSetInsert"
        )[:3]
        d = {"od": od, "l": length, "hole": hole}
        bore_r = nominal_diameter(size) / 2
        r_out, length = d["od"] / 2, d["l"]
        r_groove = r_out - 0.12 * d["od"]
        r_lead = d["hole"] / 2 - 0.05
        z = [length * f for f in (0.15, 0.4, 0.55, 0.85)]
        # Lead-in, two knurl bands separated by a groove, a top band.
        lathe_revolve(
            self,
            [
                (bore_r, 0.0),
                (r_lead, 0.0),
                (r_lead, z[0]),
                (r_out, z[0]),
                (r_out, z[1]),
                (r_groove, z[1]),
                (r_groove, z[2]),
                (r_out, z[2]),
                (r_out, z[3]),
                (r_groove, z[3]),
                (r_groove, length - 0.2),
                (r_out, length - 0.2),
                (r_out, length),
                (bore_r, length),
            ],
        )
        if with_thread:
            add_internal_thread(
                self, nominal_radius=bore_r, length=length, pitch=ISO_COARSE_PITCH[size]
            )
        self.size, self.length, self.variant = size, length, variant
        self.outer_radius = r_out
        self.pocket_diameter = d["hole"]
        self.pocket_depth = length + 0.5
        # Anchors: bottom / top (flush with the face) / axis.
        add_axial_anchors(self, length)
        # Interfaces (one per anchor): ``seat`` (same pose as ``top``) sits
        # flush in an InsertPocket; ``top`` is the tapped face a screw lands on.
        seat = self.add_anchor(make_anchor("seat", (0.0, 0.0, length)))
        self.add_interface(InsertBody(size=size), seat)
        self.add_interface(ScrewHole(size=size, depth=length, thread=True), "top")
        self.paint(BRASS)
