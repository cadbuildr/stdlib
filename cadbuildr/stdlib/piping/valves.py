"""Valve envelopes: keep-out solids for space planning, with **real** end
connections. Face-to-face is ASME B16.10 (``tables.valves``); both ends
are ASME B16.5 raised-face flanges of the valve class (OD, thickness,
raised face, bolt circle and holes, ``FlangeBoltHole`` on each back face),
so ``bolt_up`` / ``PipeRun`` bolt a valve between pipe flanges like any
flange. Everything between the flanges is an *envelope*, named so: body
cylinder, bonnet / yoke column, handwheel or lever swing clearance,
check-valve cover. Those sizes are maker-specific and **Estimated** (from
typical API 600 / API 602 / API 6D catalogue ratios), listed on each part's
``estimated``.

Frame: flow along +Z, faces at z = -L/2 (``face_a``) and z = +L/2
(``face_b``), stem / lever up +Y.
"""

from __future__ import annotations

import math
from typing import Any, ClassVar, Dict, List, Tuple

from cadbuildr.foundation import Circle, Extrusion, Point, Sketch
from cadbuildr.foundation.library import OneOf
from cadbuildr.stdlib._library import piping_part as part

from . import _geom as g
from ._base import COLORS, PipingPart
from .errors import NonStandardFitting
from .flanges import FLANGE_SIZES, HEAVY_HEX_NUT, flange_row
from .interfaces import FlangeBoltHole
from .spec import pipe_spec
from .tables.b165 import RAISED_FACE, RF_INCLUDED
from .tables.sizes import IN, nps_value
from .tables.valves import FACE_TO_FACE

__all__ = [
    "BallValveEnvelope",
    "CheckValveEnvelope",
    "GateValveEnvelope",
    "GlobeValveEnvelope",
    "ValveEnvelope",
    "valve_flange",
]


class _FlangeEnd:
    """One flanged end of a valve, looked at the way ``bolt_up`` looks at a flange."""

    def __init__(self, valve: "ValveEnvelope", side: str):
        self.valve, self.side = valve, side
        self.nps, self.pressure_class, self.row = (
            valve.nps,
            valve.pressure_class,
            valve.row,
        )
        self.bolt_in, self.z_back, self.kind = (
            valve.row["bolt"],
            -valve.flange_depth,
            "valve",
        )
        self.tf = valve.row["tf"]

    def interface(self, name: str):
        if name == "face":
            return self.valve.interface(f"face_{self.side}")
        return self.valve.interface(f"{name.replace('bolt', 'bolt_' + self.side)}")


def valve_flange(valve: "ValveEnvelope", side: str) -> _FlangeEnd:
    """A view of the valve's ``side`` ('a' / 'b') flange for :func:`bolt_up`."""
    return _FlangeEnd(valve, side)


class ValveEnvelope(PipingPart):
    """Flanged ends + envelope body; subclasses add the operator."""

    KIND: ClassVar[str] = "gate"

    def _body(self, nps, pressure_class):
        key, cls, row = flange_row(nps, pressure_class)
        ff = FACE_TO_FACE[cls].get(key, {})
        if self.KIND not in ff:
            raise NonStandardFitting(
                f"{type(self).__name__}: ASME B16.10 gives no class {cls} {self.KIND} valve "
                f"face-to-face for NPS {key}"
            )
        L = ff[self.KIND]
        self.nps, self.pressure_class, self.row, self.face_to_face = key, cls, row, L
        self._setup(standard="ASME B16.10 / B16.5 ends", material="carbon steel")
        rf = RAISED_FACE[cls]
        tf = row["tf"]
        depth = tf if RF_INCLUDED[cls] else tf + rf  # face to flange back
        self.flange_depth = depth
        spec = pipe_spec(key, "40")
        self.spec = spec
        d = nps_value(key) * IN
        nut_f = (
            HEAVY_HEX_NUT[min(HEAVY_HEX_NUT, key=lambda k: abs(k - row["bolt"]))][0]
            * IN
        )
        body_d = min(1.6 * spec.od, row["BC"] - row["hole"] - 1.1 * nut_f)
        body_d = max(body_d, spec.od + 4.0)
        self.body_d = body_d
        self.d = d
        bore = spec.ri
        h = L / 2
        loop = [
            (bore, -h), (row["R"] / 2, -h), (row["R"] / 2, -h + rf), (row["O"] / 2, -h + rf),
            (row["O"] / 2, -h + depth), (body_d / 2, -h + depth), (body_d / 2, h - depth),
            (row["O"] / 2, h - depth), (row["O"] / 2, h - rf), (row["R"] / 2, h - rf),
            (row["R"] / 2, h), (bore, h),
        ]  # fmt: skip
        if L <= 2 * depth + 1.0:
            raise NonStandardFitting(
                f"{type(self).__name__}: face-to-face shorter than two flanges"
            )
        g.revolve_z(self, loop)
        vol = g.revolved_polygon_volume(loop)
        n, bc, hole = row["n"], row["BC"], row["hole"]
        for side, z_face, zdir in (("a", -h, -1.0), ("b", h, 1.0)):
            z_back = z_face - zdir * depth
            sk = Sketch(
                g.plane(self, (0, 0, min(z_face, z_back) - 0.5), (1, 0, 0), (0, 1, 0))
            )
            circles = []
            for i in range(n):
                a = 2 * math.pi * (i + 0.5) / n
                # hole i at angle a in the face anchor's own frame
                x, y = bc / 2 * math.cos(a), zdir * bc / 2 * math.sin(a)
                circles.append(Circle(Point(sk, x, y), hole / 2))
                name = f"bolt_{side}_{i}"
                g.anchor(self, name, (x, y, z_back), (0, 0, zdir * -1.0), (1, 0, 0))
                self.add_interface(
                    FlangeBoltHole(bolt=row["bolt"], hole=round(hole, 2)),
                    name,
                    group=f"bolts_{side}",
                )
            self.add_operation(Extrusion(circles, depth + 1.0, cut=True))
            vol -= n * math.pi * (hole / 2) ** 2 * (depth - rf)
            self._end(
                f"face_{side}",
                (0, 0, z_face),
                (0, 0, zdir),
                (1, 0, 0),
                nps=key,
                end="FLG",
                pressure_class=cls,
                facing="RF",
            )
        self.solid_volume = vol
        self.estimated = [f"body envelope diameter {body_d:.0f} mm (clears the nuts)"]

    def _column(self, radius, height, wheel_d=None, wheel_t=None):
        """Bonnet / yoke column up +Y from the body axis, and a handwheel disc."""
        g.cylinder_along(
            self, (0, 0, 0), (0, 1, 0), radius, height, start=self.body_d / 2 - 1.0
        )
        self.solid_volume += math.pi * radius**2 * (height - self.body_d / 2 + 1.0)
        top = height
        if wheel_d:
            g.cylinder_along(self, (0, top, 0), (0, 1, 0), wheel_d / 2, wheel_t)
            self.solid_volume += math.pi * (wheel_d / 2) ** 2 * wheel_t
            top += wheel_t
        self.height = top  # centre line to top of the envelope (mm)
        g.anchor(self, "operator", (0, top, 0), (0, 1, 0), (0, 0, 1))

    def flange(self, side: str) -> _FlangeEnd:
        return valve_flange(self, side)

    def describe(self) -> str:
        return f"{self.KIND.title()} valve envelope NPS {self.nps} Class {self.pressure_class} RF"

    def __bom__(self) -> Dict[str, Any]:
        rec = super().__bom__()
        rec["mass_source"] = "envelope (not a valve mass)"
        rec["mass_kg"] = None
        rec["extra"] = {**rec.get("extra", {}), "face_to_face_mm": self.face_to_face}
        return rec


_CLASSES = [150, 300, 600]


@part(
    category="Piping/Valves",
    name="Gate valve envelope",
    standard="ASME B16.10 face-to-face, ASME B16.5 RF ends",
    description="Keep-out of a flanged gate valve: real B16.5 ends, body, rising-stem yoke and handwheel clearance (open).",
    example={"nps": "4", "pressure_class": 150},
)
class GateValveEnvelope(ValveEnvelope):
    """Gate valve keep-out (rising stem, fully open).

    Example::

        from cadbuildr.stdlib.piping import GateValveEnvelope

        GateValveEnvelope(nps="4", pressure_class=150)

    Interfaces (default inputs, mm): ``bolt_a_<n>`` FlangeBoltHole (n = 0 to
    7), facing +Z; ``face_a`` PipeEnd at (0, 0, -114.5), facing -Z;
    ``bolt_b_<n>`` FlangeBoltHole (n = 0 to 7), facing -Z; ``face_b`` PipeEnd
    at (0, 0, 114.5), facing +Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
    """

    KIND: ClassVar[str] = "gate"

    def __init__(
        self, nps: OneOf[FLANGE_SIZES] = "4", pressure_class: OneOf[_CLASSES] = 150
    ):
        self._body(nps, pressure_class)
        wheel = 100 + 1.8 * self.d
        self._column(0.28 * self.body_d, 150 + 5.5 * self.d, wheel, 0.08 * wheel)
        self.estimated += [
            "open height 150 + 5.5 d, handwheel 100 + 1.8 d (d = NPS in mm)"
        ]


@part(
    category="Piping/Valves",
    name="Globe valve envelope",
    standard="ASME B16.10 face-to-face, ASME B16.5 RF ends",
    description="Keep-out of a flanged globe valve: real B16.5 ends, body, bonnet and handwheel clearance (open).",
    example={"nps": "4", "pressure_class": 150},
)
class GlobeValveEnvelope(ValveEnvelope):
    """Globe valve keep-out (fully open).

    Example::

        from cadbuildr.stdlib.piping import GlobeValveEnvelope

        GlobeValveEnvelope(nps="4", pressure_class=150)

    Interfaces (default inputs, mm): ``bolt_a_<n>`` FlangeBoltHole (n = 0 to
    7), facing +Z; ``face_a`` PipeEnd at (0, 0, -146), facing -Z;
    ``bolt_b_<n>`` FlangeBoltHole (n = 0 to 7), facing -Z; ``face_b`` PipeEnd
    at (0, 0, 146), facing +Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
    """

    KIND: ClassVar[str] = "globe"

    def __init__(
        self, nps: OneOf[FLANGE_SIZES] = "4", pressure_class: OneOf[_CLASSES] = 150
    ):
        self._body(nps, pressure_class)
        wheel = 100 + 1.8 * self.d
        self._column(0.32 * self.body_d, 120 + 4.0 * self.d, wheel, 0.08 * wheel)
        self.estimated += [
            "open height 120 + 4 d, handwheel 100 + 1.8 d (d = NPS in mm)"
        ]


@part(
    category="Piping/Valves",
    name="Ball valve envelope",
    standard="ASME B16.10 face-to-face (long pattern), ASME B16.5 RF ends",
    description="Keep-out of a flanged full-bore ball valve: real B16.5 ends, body, stem and the lever's swing.",
    example={"nps": "4", "pressure_class": 150},
)
class BallValveEnvelope(ValveEnvelope):
    """Ball valve keep-out: the lever envelope is the full quarter-turn swing
    (a disc of the lever length).

    Example::

        from cadbuildr.stdlib.piping import BallValveEnvelope

        BallValveEnvelope(nps="4", pressure_class=150)

    Interfaces (default inputs, mm): ``bolt_a_<n>`` FlangeBoltHole (n = 0 to
    7), facing +Z; ``face_a`` PipeEnd at (0, 0, -114.5), facing -Z;
    ``bolt_b_<n>`` FlangeBoltHole (n = 0 to 7), facing -Z; ``face_b`` PipeEnd
    at (0, 0, 114.5), facing +Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
    """

    KIND: ClassVar[str] = "ball"

    def __init__(
        self, nps: OneOf[FLANGE_SIZES] = "4", pressure_class: OneOf[_CLASSES] = 150
    ):
        self._body(nps, pressure_class)
        lever = 2.0 * self.face_to_face
        self.lever_length = lever
        self._column(
            0.18 * self.body_d, self.body_d / 2 + 40 + 0.4 * self.d, 2 * lever, 25.0
        )
        self.estimated += [
            "lever length 2 x face-to-face, stem height body/2 + 40 + 0.4 d; swing disc = lever radius"
        ]


@part(
    category="Piping/Valves",
    name="Swing check valve envelope",
    standard="ASME B16.10 face-to-face, ASME B16.5 RF ends",
    description="Keep-out of a flanged swing check valve: real B16.5 ends, body and cover.",
    example={"nps": "4", "pressure_class": 150},
)
class CheckValveEnvelope(ValveEnvelope):
    """Swing check valve keep-out (flow +Z).

    Example::

        from cadbuildr.stdlib.piping import CheckValveEnvelope

        CheckValveEnvelope(nps="4", pressure_class=150)

    Interfaces (default inputs, mm): ``bolt_a_<n>`` FlangeBoltHole (n = 0 to
    7), facing +Z; ``face_a`` PipeEnd at (0, 0, -146), facing -Z;
    ``bolt_b_<n>`` FlangeBoltHole (n = 0 to 7), facing -Z; ``face_b`` PipeEnd
    at (0, 0, 146), facing +Z.

    Args:
        nps: nominal pipe size.
        pressure_class: 150, 300 or 600.
    """

    KIND: ClassVar[str] = "check"

    def __init__(
        self, nps: OneOf[FLANGE_SIZES] = "4", pressure_class: OneOf[_CLASSES] = 150
    ):
        self._body(nps, pressure_class)
        self._column(0.42 * self.body_d, 0.6 * self.body_d + 0.5 * self.d)
        self.estimated += ["cover height 0.6 body + 0.5 d"]
