"""T-slot nut for 6 mm aluminium-extrusion slots (2020 / 2040 series)."""

from typing import ClassVar

from cadbuildr.foundation import Part, Sketch, Circle, Extrusion, make_anchor
from cadbuildr.foundation.interfaces import NutSeat, TSlotNutSeat
from cadbuildr.foundation.library import OneOf, part
from cadbuildr.stdlib.common import (
    rectangle_shape,
    add_internal_thread,
    add_axial_anchors,
    require_option,
)


@part(
    category="Fasteners/Nuts",
    name="T-Slot Nut (6 mm)",
    standard="6 mm slot · 2020 / 2040 series",
    description="Slide-in T-nut for the 6 mm slot of 2020/2040 aluminium extrusion: wide flange under the lips, narrow neck through the opening.",
    inputs={"with_thread": {"label": "Modeled thread"}},
    catalog_id="t-slot-nut-6mm",
    example={"size": "M5"},
)
class TSlotNut(Part):
    """Slide-in T-nut for the 6 mm slot of 2020/2040 aluminium extrusion: wide
    flange under the lips, narrow neck through the opening.

    Example::

        from cadbuildr.stdlib.fasteners import TSlotNut

        TSlotNut(size="M5", with_thread=True)

    Interfaces (default inputs, mm): ``top`` NutSeat at (0, 0, 3.2), facing +Z;
    ``slot_seat`` TSlotNutSeat at (0, 0, 3.2), facing +Z.
    """

    # Geometry of the 6 mm slot interface (mm), shared by all thread sizes.
    FLANGE_W: ClassVar[float] = 10.0  # across the slot, catches under the lips
    NECK_W: ClassVar[float] = 5.8  # passes through the 6 mm opening
    LENGTH: ClassVar[float] = 6.0  # along the slot
    FLANGE_H: ClassVar[float] = 1.6
    NECK_H: ClassVar[float] = 1.6
    PITCH: ClassVar[dict[str, float]] = {"M3": 0.5, "M4": 0.7, "M5": 0.8, "M6": 1.0}

    def __init__(self, size: OneOf[PITCH] = "M5", with_thread: bool = True):
        """Args:
        size: thread of the nut (M3 – M6; the slot geometry is shared).
        with_thread: model the helical thread (slower to render).
        """
        require_option(self.PITCH, size, what="size", owner="TSlotNut")
        nominal = float(size[1:])
        total_h = self.FLANGE_H + self.NECK_H

        flange = rectangle_shape(Sketch(self.xy()), self.FLANGE_W, self.LENGTH)
        self.add_operation(Extrusion(flange, 0, self.FLANGE_H))
        neck = rectangle_shape(Sketch(self.xy()), self.NECK_W, self.LENGTH)
        self.add_operation(Extrusion(neck, self.FLANGE_H, total_h))

        bore = Circle(Sketch(self.xy()).origin, nominal / 2)
        self.add_operation(Extrusion(bore, 0, total_h, cut=True))
        if with_thread:
            add_internal_thread(
                self, nominal_radius=nominal / 2, length=total_h, pitch=self.PITCH[size]
            )
        # Anchors: flange underside (bottom), neck top (top, flush with the
        # extrusion face — mate it on an AluExtrusion slot anchor), the
        # flange shoulder that bears under the slot lips, and the bore axis.
        self.thickness = total_h
        add_axial_anchors(self, total_h)
        self.add_anchor(make_anchor("flange_seat", (0.0, 0.0, self.FLANGE_H)))
        # Interfaces: the neck top (flush with the profile face) takes the
        # screw's clamped face (NutSeat on ``top``) and sits in a 6 mm slot
        # (``slot_seat``, same place, +X along the slot).
        self.add_interface(NutSeat(size=size), "top")
        seat = make_anchor(
            "slot_seat",
            (0.0, 0.0, total_h),
            z_axis=(0.0, 0.0, 1.0),
            x_axis=(0.0, 1.0, 0.0),
        )
        self.add_interface(TSlotNutSeat(slot=6), seat)
        self.paint("grey")
        self.size = size
