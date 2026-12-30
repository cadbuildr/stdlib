"""BSP G port boss, G1/4 stop plug and hose barb (PC liquid-cooling sizes).

Numbers:

- G threads (ISO 228-1, parallel) seal on the face, by an O-ring or bonded
  washer, not on the thread [S80]; PC-cooling fittings use an O-ring [S85].
  Tap drill = the G 80 % column of [S80] (``pipe_thread``).
- G1/4 stop plug head Ø18 x 8.5 high, sealed by a hidden O-ring [S85].
- Male thread length of a G1/4 fitting 4.5 mm (retailer listings, search
  summary in the map); a stop plug lists 8 mm "length / depth" [S86] — the
  port is tapped 8 deep so both fit.
- Hose barbs: no dimensional standard. Barb nominal = hose ID; a 1/2 in
  barb measures 0.53-0.56 in, i.e. 6-12 % over the ID [S89]. Ridge count,
  angle and edge drive pull-off; a too-sharp edge cuts soft tube [S88].
  The defaults below are CADbuildr choices inside that range — leak- and
  pull-test them.

Threads are drawn as plain cylinders at the major (male) / tap-drill
(female) diameter: a foundation ``Thread`` combined with a boolean does not
paint.
"""

from __future__ import annotations

import math

from cadbuildr.foundation import Circle, Extrusion, Part, Point, Sketch, make_anchor
from cadbuildr.foundation.interfaces import PlaneFace
from cadbuildr.foundation.library import Num, OneOf, part

from cadbuildr.stdlib.interfaces import Port, PortEnd
from cadbuildr.stdlib.standards._common import StandardsError
from cadbuildr.stdlib.standards.special_threads import pipe_thread
from cadbuildr.stdlib.choices import pick

from ._profile import BRASS, NICKEL, revolve

__all__ = [
    "BARB_OVERSIZE",
    "BARB_RAMP_ANGLE",
    "G_PORT_DEPTH",
    "G_THREADS",
    "G14_PLUG_HEAD",
    "HoseBarb",
    "MALE_THREAD_LENGTH",
    "PortPlug",
    "ThreadedPortBoss",
]

G_THREADS = ["G1/8", "G1/4", "G3/8", "G1/2"]
#: Tapped depth of a G port: the 8 mm stop-plug length [S86].
G_PORT_DEPTH = 8.0
#: Male thread length of a G1/4 fitting (map §4.7, retailer search summary).
MALE_THREAD_LENGTH = 4.5
#: G1/4 stop-plug head (diameter, height) [S85].
G14_PLUG_HEAD = (18.0, 8.5)
#: Barb ridge over the hose ID: 8 %, inside the 6-12 % of a measured 1/2 in barb [S89].
BARB_OVERSIZE = 0.08
#: Barb ramp half-angle from the axis (deg). CADbuildr choice; [S88] gives no number.
BARB_RAMP_ANGLE = 15.0
#: Straight land after each ramp, as a fraction of the hose ID (drawn).
BARB_LAND = 0.12
#: Flow bore through a fitting, fraction of the hose ID (drawn; keeps a
#: wall of >= 0.2 ID under the barb root).
BARB_BORE = 0.6


def _collar_d(major: float) -> float:
    """Collar / boss face diameter: the 18 mm G1/4 plug head [S85] for
    G1/4 and smaller, else the thread major + 5 mm (drawn)."""
    return max(G14_PLUG_HEAD[0], round(major + 5.0, 1))


@part(
    category="Fittings/Ports",
    name="Threaded port boss (BSP G)",
    standard="ISO 228-1 G (BSPP)",
    description=(
        "Round boss with a tapped BSP G port on top (tap-drill bore, face-sealed"
        " by the fitting's O-ring) and a flow passage through the bottom. The"
        " port carries a thread Port for fittings, plugs and barbs."
    ),
    configurations={
        "G1/4 (PC cooling)": dict(thread="G1/4"),
        "G1/2": dict(thread="G1/2", height=18),
    },
    catalog_id="g-port-boss",
    example={"thread": "G1/4"},
)
class ThreadedPortBoss(Part):
    """Boss along +Z from the mounting face (z = 0) to the port face (z =
    ``height``). Anchors: ``port`` (port face, +Z out;
    ``Port(kind="thread", size=thread)``), ``base`` (z = 0, +Z down;
    ``PlaneFace``).

    Example::

        from cadbuildr.stdlib.fittings import ThreadedPortBoss

        ThreadedPortBoss(thread="G1/4")

    Args:
        thread: BSP G size of the port.
        height: boss height.
        depth: tapped depth (default: the 8 mm stop-plug length [S86]).
    """

    def __init__(
        self,
        thread: OneOf[G_THREADS] = "G1/4",
        height: Num(min=6, max=60, step=0.5, unit="mm") = 12.0,
        depth: Num(min=3, max=40, step=0.5, unit="mm") = G_PORT_DEPTH,
    ):
        thread = pick("thread", thread, G_THREADS)
        t = pipe_thread(thread)
        if t.tapered:
            raise StandardsError(f"{thread}: a port boss takes a parallel G thread")
        h, dep = float(height), float(depth)
        if dep > h - 1.0:
            raise StandardsError(
                f"port depth {dep:g} mm leaves less than 1 mm floor in a {h:g} mm boss"
            )
        face_d = _collar_d(t.major) + 4.0  # 2 mm wall round the fitting's collar
        passage = round(t.tap_drill * BARB_BORE, 2)
        revolve(
            self,
            [
                (passage / 2.0, 0.0),
                (face_d / 2.0, 0.0),
                (face_d / 2.0, h),
                (t.tap_drill / 2.0, h),
                (t.tap_drill / 2.0, h - dep),
                (passage / 2.0, h - dep),
            ],
        )
        self.add_interface(
            Port(kind="thread", size=t.designation),
            self.add_anchor(make_anchor("port", (0.0, 0.0, h))),
        )
        self.add_interface(
            PlaneFace(name="base"),
            self.add_anchor(make_anchor("base", (0.0, 0.0, 0.0), z_down=True)),
        )
        self.thread, self.height, self.depth = t, h, dep
        self.face_d, self.passage_d = face_d, passage
        self.paint(NICKEL)


@part(
    category="Fittings/Ports",
    name="G1/4 stop plug",
    standard="ISO 228-1 G1/4 (PC liquid cooling)",
    description=(
        "Stop plug for a G1/4 port: Ø18 x 8.5 head [S85] over a 4.5 mm male thread"
        " (drawn plain at the major diameter); seals on the face by its O-ring."
    ),
    configurations={"G1/4": dict(thread="G1/4")},
    catalog_id="g14-stop-plug",
    example={"thread": "G1/4"},
)
class PortPlug(Part):
    """Plug along +Z: thread stub z = -4.5 .. 0, head z = 0 .. 8.5.
    Anchors: ``seat`` (head underside, +Z down into the port;
    ``PortEnd(kind="thread")``), ``top`` (+Z up; ``PlaneFace``).

    Example::

        from cadbuildr.stdlib.fittings import PortPlug

        PortPlug(thread="G1/4")

    Args:
        thread: port thread (only G1/4 has a sourced head [S85]).
    """

    def __init__(self, thread: OneOf[["G1/4"]] = "G1/4"):
        thread = pick("thread", thread, ["G1/4"])
        t = pipe_thread(thread)
        head_d, head_h = G14_PLUG_HEAD
        L = MALE_THREAD_LENGTH
        revolve(
            self,
            [
                (0.0, -L),
                (t.major / 2.0 - 0.3, -L),
                (t.major / 2.0, -L + 0.3),
                (t.major / 2.0, 0.0),
                (head_d / 2.0, 0.0),
                (head_d / 2.0, head_h - 0.5),
                (head_d / 2.0 - 0.5, head_h),
                (0.0, head_h),
            ],
        )
        # hex key socket (5 mm, drawn) so the head reads as a plug
        hex_r = 5.0 / math.sqrt(3.0)
        s = Sketch(self.xy())
        s.pencil.move_to(hex_r, 0.0)
        for k in range(1, 6):
            a = math.pi / 3.0 * k
            s.pencil.line_to(hex_r * math.cos(a), hex_r * math.sin(a))
        self.add_operation(
            Extrusion(s.pencil.close(), head_h - 4.0, head_h + 0.1, cut=True)
        )
        self.add_interface(
            PortEnd(kind="thread", size=t.designation),
            self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0), z_down=True)),
        )
        self.add_interface(
            PlaneFace(name="top"),
            self.add_anchor(make_anchor("top", (0.0, 0.0, head_h))),
        )
        self.thread = t
        self.paint(NICKEL)


@part(
    category="Fittings/Ports",
    name="Hose barb (G thread)",
    standard="no dimensional standard (barb = hose ID)",
    description=(
        "Hose barb sized by the hose ID: sawtooth ridges 8 % over the ID [S89],"
        " a collar and a male G thread that screws into a G port. Defaults are"
        " CADbuildr choices; leak- and pull-test them [S88]."
    ),
    configurations={
        "10 mm ID (3/8), G1/4": dict(hose_id=10.0, thread="G1/4"),
        "13 mm ID (1/2), G1/4": dict(hose_id=13.0, thread="G1/4"),
        "6 mm ID, G1/8": dict(hose_id=6.0, thread="G1/8", barbs=2),
    },
    catalog_id="hose-barb",
    example={"hose_id": 10.0, "thread": "G1/4"},
)
class HoseBarb(Part):
    """Barb along +Z: male thread z = -``thread_length`` .. 0, collar z = 0
    .. ``collar_h``, barbs above to the tip at z = ``length``.

    Anchors: ``seat`` (collar underside, +Z down into the port;
    ``PortEnd(kind="thread")``), ``hose_end`` (barb tip, +Z up;
    ``PortEnd(kind="barb", size=hose_id)``).

    Example::

        from cadbuildr.stdlib.fittings import HoseBarb

        HoseBarb(hose_id=10.0, thread="G1/4")

    Args:
        hose_id: hose inside diameter (the barb's nominal size).
        thread: male BSP G thread.
        barbs: number of ridges.
        oversize: ridge diameter over the hose ID (fraction).
        ramp_angle: ridge ramp half-angle from the axis (deg).
        thread_length: male thread length.
    """

    def __init__(
        self,
        hose_id: Num(min=3, max=40, step=0.5, unit="mm") = 10.0,
        thread: OneOf[G_THREADS] = "G1/4",
        barbs: Num(min=1, max=6, step=1) = 3,
        oversize: Num(min=0.02, max=0.2, step=0.01) = BARB_OVERSIZE,
        ramp_angle: Num(min=5, max=45, step=1, unit="deg") = BARB_RAMP_ANGLE,
        thread_length: Num(min=2, max=20, step=0.5, unit="mm") = MALE_THREAD_LENGTH,
    ):
        thread = pick("thread", thread, G_THREADS)
        t = pipe_thread(thread)
        d, n = float(hose_id), int(barbs)
        ridge = d * (1.0 + float(oversize))
        rise = (ridge - d) / 2.0
        ramp = rise / math.tan(math.radians(float(ramp_angle)))
        land = BARB_LAND * d
        bore = min(BARB_BORE * d, t.tap_drill * BARB_BORE)
        if bore >= d - 1.0:
            raise StandardsError(f"hose ID {d:g} too small for a flow bore")
        collar_d = _collar_d(t.major)
        if ridge > collar_d:
            collar_d = round(ridge + 4.0, 1)
        collar_h = 6.0 if collar_d <= 20 else 8.0  # drawn wrench / grip height
        neck = 2.0  # plain shank between collar and first ridge (drawn)
        Lt = float(thread_length)
        z = collar_h + neck
        outer = [(t.major / 2.0, -Lt), (t.major / 2.0, 0.0)]
        outer += [
            (collar_d / 2.0, 0.0),
            (collar_d / 2.0, collar_h),
            (d / 2.0, collar_h),
        ]
        # ridges from the collar up: land at the ridge Ø, then the ramp down
        # toward the tip (the hose slides up the ramp, the step holds it)
        for _ in range(n):
            outer += [(d / 2.0, z), (ridge / 2.0, z), (ridge / 2.0, z + land)]
            z += land + ramp
            outer += [(d / 2.0, z)]
        tip = z + 1.0
        outer += [(d / 2.0, tip)]
        pts = [(bore / 2.0, -Lt)] + outer + [(bore / 2.0, tip)]
        revolve(self, _dedupe(pts))
        self.add_interface(
            PortEnd(kind="thread", size=t.designation),
            self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0), z_down=True)),
        )
        self.add_interface(
            PortEnd(kind="barb", size=d),
            self.add_anchor(make_anchor("hose_end", (0.0, 0.0, tip))),
        )
        self.thread, self.hose_id, self.ridge_d, self.bore = t, d, ridge, bore
        self.length, self.collar_h, self.collar_d = tip, collar_h, collar_d
        self.paint(BRASS)


def _dedupe(pts):
    out = []
    for p in pts:
        if not out or (abs(out[-1][0] - p[0]) > 1e-9 or abs(out[-1][1] - p[1]) > 1e-9):
            out.append(p)
    return out
