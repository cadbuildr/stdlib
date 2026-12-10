"""Piping interfaces and mate rules.

* ``PipeEnd(nps, schedule, end, pressure_class, od, gender)`` sits on every
  pipe / fitting / flange / valve end, +Z pointing out of the end, origin
  where the mating end's origin lands:

  - ``BW``: the weld-end face (bevel root). ``BW`` mates ``BW``: same NPS,
    same OD and the same schedule (wall), else the joint needs a taper
    transition (ASME B31.3 Fig. 328.4.2) and ``connect`` refuses it.
  - ``SO`` (slip-on flange bore) mates ``PE``: the pipe end sits inset
    from the flange face for the inside fillet weld.
  - ``SW`` (socket) mates ``PE`` (plain pipe end). The socket's origin is
    1.6 mm short of the socket bottom: the expansion gap ASME B31.1 /
    B31.3 require before welding.
  - ``THD`` female mates ``THD`` male, same NPS (ASME B1.20.1 NPT). The
    female origin is at the hand-tight plus wrench make-up depth
    (L1 + 3 threads).
  - ``FLG`` mates ``FLG``: same NPS, same pressure class and facing; a
    gasket sits between two flanges (both its sides are ``FLG``).

* ``FlangeBoltHole(bolt)`` on the back face of every flange bolt hole, and
  ``NutFace(bolt)`` (heavy hex nut bearing face) / ``StudSeat(bolt)`` (where
  a stud passes the back face) mate it rigidly, same bolt diameter.

``connect(a, b, roll=deg)`` turns the mate about the pipe axis (clocks a
fitting); ``connect(a, b, gap=mm)`` leaves a weld root gap on a BW joint.
:func:`end_mismatch` gives the same verdict as the rule without an
assembly (``PipeRun`` uses it to fail early with :class:`EndMismatch`).
"""

from __future__ import annotations

import math
from typing import Any, List, Optional

from cadbuildr.foundation.interfaces import Interface, Mate, mate_rule, same_value

from .errors import EndMismatch

__all__ = [
    "END_TYPES",
    "LapBacking",
    "LapSeat",
    "FlangeBoltHole",
    "NutFace",
    "PipeEnd",
    "StudSeat",
    "check_ends",
    "end_mismatch",
]

END_TYPES = ("BW", "PE", "SW", "SO", "THD", "FLG")

# Which end types join (order-insensitive).
_PAIRS = {
    ("BW", "BW"), ("SW", "PE"), ("PE", "SW"), ("SO", "PE"), ("PE", "SO"),
    ("THD", "THD"), ("FLG", "FLG"),
}  # fmt: skip


class PipeEnd(Interface):
    """A pipe / fitting end (+Z out of the end). ``end``: BW, PE, SW, THD or
    FLG; ``gender`` for THD (``male`` / ``female``); ``pressure_class`` and
    ``facing`` for FLG."""

    PARAMS = ("nps", "schedule", "end", "od", "pressure_class", "facing", "gender")
    ROLE = "neutral"
    AXISYMMETRIC = True


class FlangeBoltHole(Interface):
    """Back-face end of a flange bolt hole (+Z out of the back face)."""

    PARAMS = ("bolt", "hole")
    ROLE = "female"
    AXISYMMETRIC = True


class NutFace(Interface):
    """Bearing face of a heavy hex nut (+Z out of the bearing face)."""

    PARAMS = ("bolt",)
    ROLE = "male"
    AXISYMMETRIC = True


class StudSeat(Interface):
    """Where a stud bolt crosses a flange back face (+Z along the stud,
    out of the joint)."""

    PARAMS = ("bolt",)
    ROLE = "male"
    AXISYMMETRIC = True


class LapSeat(Interface):
    """Back of a stub-end lap (+Z out of the lap back, toward the pipe)."""

    PARAMS = ("nps",)
    ROLE = "male"
    AXISYMMETRIC = True


class LapBacking(Interface):
    """Front face of a lap-joint flange that bears on the stub-end lap
    (+Z out of the front face)."""

    PARAMS = ("nps",)
    ROLE = "female"
    AXISYMMETRIC = True


def end_mismatch(a: PipeEnd, b: PipeEnd) -> List[str]:
    """Why two pipe ends cannot be joined ([] when they can)."""
    pa, pb = a.params, b.params
    why: List[str] = []
    ea, eb = pa.get("end"), pb.get("end")
    if (ea, eb) not in _PAIRS:
        why.append(
            f"end types {ea} and {eb} do not join (BW-BW, SW-PE, SO-PE, THD-THD, FLG-FLG)"
        )
    if str(pa.get("nps")) != str(pb.get("nps")):
        why.append(f"size {pa.get('nps')} != {pb.get('nps')}")
    od_a, od_b = pa.get("od"), pb.get("od")
    if od_a is not None and od_b is not None and not same_value(od_a, od_b, tol=0.05):
        why.append(f"outside diameter {od_a} != {od_b} mm")
    if ea == eb == "BW" and str(pa.get("schedule")) != str(pb.get("schedule")):
        why.append(
            f"schedule {pa.get('schedule')} != {pb.get('schedule')}: walls differ, "
            "use a matching schedule (or a taper transition)"
        )
    if ea == eb == "THD" and pa.get("gender") == pb.get("gender"):
        why.append(f"both threads are {pa.get('gender')}")
    if ea == eb == "FLG":
        ca, cb = pa.get("pressure_class"), pb.get("pressure_class")
        if ca is not None and cb is not None and int(ca) != int(cb):
            why.append(f"class {ca} flange on class {cb}: bolt patterns differ")
        fa, fb = pa.get("facing"), pb.get("facing")
        if fa is not None and fb is not None and fa != fb:
            why.append(f"facing {fa} != {fb}")
    return why


def check_ends(a: PipeEnd, b: PipeEnd) -> None:
    """Raise :class:`EndMismatch` when ``a`` and ``b`` do not join."""
    why = end_mismatch(a, b)
    if why:
        raise EndMismatch("; ".join(why))


@mate_rule(PipeEnd, PipeEnd)
def pipe_end_to_end(a, b, ctx, roll: float = 0.0, gap: float = 0.0):
    """Two pipe ends joined on a common axis (weld, socket, thread or flange)."""
    for reason in end_mismatch(a, b):
        ctx.require(False, reason)
    if gap and not (a.params.get("end") == b.params.get("end") == "BW"):
        ctx.require(False, "gap= is a butt-weld root gap; only BW ends take it")
    return Mate(
        at=[0.0, 0.0, float(gap)] if gap else None, rotate=math.radians(float(roll))
    )


@mate_rule(StudSeat, FlangeBoltHole)
def stud_through_hole(stud, hole, ctx):
    """A stud bolt through a flange bolt hole."""
    _same_bolt(stud, hole, ctx)
    return None


@mate_rule(NutFace, FlangeBoltHole)
def nut_on_flange(nut, hole, ctx):
    """A heavy hex nut bearing on the flange back face around its hole."""
    _same_bolt(nut, hole, ctx)
    return None


def _same_bolt(a: Any, b: Any, ctx: Any) -> Optional[bool]:
    return ctx.require(
        same_value(a.params.get("bolt"), b.params.get("bolt"), tol=1e-3),
        f"bolt {a.params.get('bolt')} in != hole for {b.params.get('bolt')} in",
    )


@mate_rule(LapSeat, LapBacking, equal=["nps"])
def lap_flange_on_stub(lap, backing, ctx):
    """A lap-joint flange slid onto its stub end, bearing on the lap."""
    return None
