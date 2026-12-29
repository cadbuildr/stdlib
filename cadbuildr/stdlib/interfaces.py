"""Interface types stdlib adds to the foundation vocabulary, with their rules.

Foundation ships the core types (``ScrewHole``, ``Shaft``, ``BearingSeat``,
``TSlot``...). Catalogue families that need a mating site foundation does not
have declare it here, the same way any library may
(:mod:`cadbuildr.foundation.interfaces.types`): subclass ``Interface`` and
register a ``mate_rule``. Importing a stdlib part module imports this one, so
``assembly.connect`` knows the rules whenever the parts exist.

* ``InsertPocket(size)`` (female, a blind hole sized for a heat-set insert,
  +Z out of the face) <-> ``InsertBody(size)`` (the insert's top face, +Z
  out of it): rigid, flush (same +Z).
* ``RailTrack(series)`` (a profile rail's datum: bottom centre, +Z along the
  rail, +X up) <-> ``RailBlock(series)`` (a carriage's datum, same frame):
  slider — the carriage runs along the rail (``offset``).
* ``Port(kind, size, rating)`` (female, a fluid connection on a body: +Z
  out of the sealing face along the flow axis) <-> ``PortEnd(kind, size)``
  (the mating end of a fitting / plug / pipe, +Z out of its end): rigid,
  face to face, same ``kind`` and ``size``. ``kind`` is ``"thread"``
  (``size`` "G1/4", "1/2 NPT"), ``"flange"`` (``size`` "EN 1092-1 DN25",
  "ASME B16.5 NPS 1", ``rating`` "PN16" / "Class 150"), ``"barb"``
  (``size`` = hose ID, mm), ``"tube"`` (push-fit, ``size`` = tube OD) or
  ``"weld"`` (``size`` = pipe OD). ``Port`` <-> ``Port`` bolts two flanges
  face to face; :func:`ports_mate` refuses EN with ASME, and PN10 with PN16
  above DN150 (fluids-aero map §5.2).
"""

from __future__ import annotations

from cadbuildr.foundation.interfaces import ContactZone, Interface, mate_rule
from cadbuildr.foundation.interfaces.types import same_value

__all__ = [
    "InsertBody",
    "InsertPocket",
    "PORT_KINDS",
    "Port",
    "PortEnd",
    "RailBlock",
    "RailTrack",
    "ports_mate",
]

PORT_KINDS = ("thread", "flange", "barb", "tube", "weld")


class InsertPocket(Interface):
    """Mouth of a pocket for a heat-set / press-fit threaded insert (+Z out
    of the face, the pocket along -Z)."""

    PARAMS = ("size", "depth")
    ROLE = "female"
    AXISYMMETRIC = True

    def contact_zones(self):
        if self.size is None or self.depth is None:
            return ()
        return (ContactZone("insert", "female", self.size, z0=-float(self.depth), z1=0.0),)


class InsertBody(Interface):
    """Top face of a threaded insert (+Z out of it; it sits flush).

    ``D``: diameter over the knurl or outer thread; ``hole``: the hole it is
    made for; ``length``. What lies between the two diameters is pressed or
    melted into the wall of the pocket."""

    PARAMS = ("size", "D", "hole", "length")
    ROLE = "male"
    AXISYMMETRIC = True

    def contact_zones(self):
        if None in (self.size, self.D, self.hole, self.length):
            return ()
        r_in, r_out = float(self.hole) / 2, float(self.D) / 2
        z0 = -float(self.length)
        return (ContactZone("insert", "male", self.size, r_in, r_out, z0, 0.0),)


class RailTrack(Interface):
    """Datum of a profile (miniature) linear rail: bottom centre at the rail
    start, +Z along the rail, +X up out of the mounting face."""

    PARAMS = ("series",)
    ROLE = "female"


class RailBlock(Interface):
    """Datum of a rail carriage, in the rail's frame (bottom of the rail,
    +Z along the rail, +X up): a block on its rail shares the frame."""

    PARAMS = ("series",)
    ROLE = "male"


@mate_rule(InsertBody, InsertPocket, flip=False, equal=["size"])
def insert_in_pocket(body, pocket, ctx):
    """A threaded insert pressed flush into its pocket."""
    return None


@mate_rule(RailBlock, RailTrack, joint="slider", flip=False, equal=["series"])
def carriage_on_rail(block, track, ctx):
    """A carriage runs along its rail (offset along the rail)."""
    return None


class Port(Interface):
    """A fluid port on a body (pump inlet / outlet, block, boss, flange
    face): origin on the sealing face, +Z out along the flow axis."""

    PARAMS = ("kind", "size", "rating")
    ROLE = "female"

    def __init__(self, *args, **params):
        super().__init__(*args, **params)
        kind = self.params.get("kind")
        if kind is not None and kind not in PORT_KINDS:
            raise ValueError(f"Port kind {kind!r}: choose from {list(PORT_KINDS)}")


class PortEnd(Interface):
    """The mating end of a fitting, plug or pipe (+Z out of the end, into
    the port it screws / bolts / pushes into)."""

    PARAMS = ("kind", "size", "rating")
    ROLE = "male"

    def __init__(self, *args, **params):
        super().__init__(*args, **params)
        kind = self.params.get("kind")
        if kind is not None and kind not in PORT_KINDS:
            raise ValueError(f"PortEnd kind {kind!r}: choose from {list(PORT_KINDS)}")


def _rating_class(size, rating) -> str:
    """EN 1092-1 PN10 and PN16 are one class up to DN150 (map §5.2)."""
    s = str(size or "")
    if rating in ("PN10", "PN16") and "DN" in s:
        try:
            if int(s.split("DN")[-1].strip()) <= 150:
                return "PN10/16"
        except ValueError:
            pass
    return str(rating)


def ports_mate(a, b) -> list:
    """Reasons two port specs do not connect (empty list: they do)."""
    out = []
    if a.kind != b.kind:
        out.append(f"port kinds differ: {a.kind} vs {b.kind}")
        return out
    sa, sb = str(a.size or ""), str(b.size or "")
    if a.kind == "flange" and (sa.startswith("EN") != sb.startswith("EN")):
        out.append(
            f"{sa} and {sb}: EN 1092-1 and ASME B16.5 flanges never bolt together"
        )
        return out
    if a.size is not None and b.size is not None and not same_value(a.size, b.size):
        out.append(f"port sizes differ: {a.size} vs {b.size}")
    if (
        a.rating is not None
        and b.rating is not None
        and _rating_class(a.size, a.rating) != _rating_class(b.size, b.rating)
    ):
        out.append(f"flange ratings differ: {a.rating} vs {b.rating}")
    return out


@mate_rule(PortEnd, Port)
def fitting_in_port(end, port, ctx):
    """A fitting, plug or pipe end seated in a port, face to face."""
    for reason in ports_mate(end, port):
        ctx.require(False, reason)
    return None


@mate_rule(Port, Port)
def flange_to_flange(a, b, ctx):
    """Two flange faces bolted together (same standard, size and class)."""
    for reason in ports_mate(a, b):
        ctx.require(False, reason)
    return None
