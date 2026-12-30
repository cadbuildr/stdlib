"""Straight pipe and tube: ASME steel, EN 10220 steel, ASTM B88 copper and
ASTM D1785 PVC. Each is a hollow lathe body along +Z from ``end_a`` (z=0)
to ``end_b`` (z=length) with the end preparation the end type calls for:

* ``BW``: ASME B16.25 weld bevel (37.5 deg, 1.6 mm land; compound over
  22 mm wall; square under 3 mm);
* ``PE``: plain square end (socket-weld, copper sweat, PVC solvent);
* ``THD``: ASME B1.20.1 NPT, cosmetic: the threaded length L2 is the 1:16
  taper cone at the thread major diameter (no helix: the kernel's thread
  op is cylindrical), the thread data is on ``part.thread``.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from cadbuildr.foundation.library import Num, OneOf
from cadbuildr.stdlib._library import piping_part as part

from . import _geom as g
from ._base import COLORS, PipingPart
from .errors import PipingError, UnknownSchedule
from .spec import PipeSpec, copper_spec, en_spec, pipe_spec, pvc_spec
from .tables.b1611 import NPT_SIZES, NPT_TAPER, npt
from .tables.pipe import COPPER_TUBE, EN_PIPE, PVC_PIPE, SCHEDULES, STEEL_PIPE

__all__ = ["CopperTube", "ENPipe", "PVCPipe", "Pipe", "pipe_profile", "PipeBase"]

END_PREPS = ("BW", "PE", "THD")


def _end_profile(
    spec: PipeSpec, prep: str
) -> Tuple[List[Tuple[float, float]], Dict[str, Any]]:
    """(r, setback) points from the bore to the OD at one end, and the
    thread data (THD)."""
    ri, ro = spec.ri, spec.ro
    if prep == "BW":
        return g.bevel_profile(ri, spec.wall), {}
    if prep == "PE":
        return [(ri, 0.0), (ro, 0.0)], {}
    t = npt(spec.nps)
    major0 = t["major0"] / 2.0
    # The cone at the thread major diameter runs out on the pipe OD.
    run = min(t["L2"], (ro - major0) * 2.0 / NPT_TAPER)
    data = dict(t, cosmetic_length=run)
    return [(ri, 0.0), (major0, 0.0), (ro, run)], data


def pipe_profile(spec: PipeSpec, length: float, prep_a: str, prep_b: str):
    """The closed (r, z) lathe profile of a straight pipe and its thread data."""
    a, ta = _end_profile(spec, prep_a)
    b, tb = _end_profile(spec, prep_b)
    pts = [(r, z) for r, z in a]
    pts += [(r, length - z) for r, z in reversed(b)]
    if pts[-1][0] != spec.ri:
        pts.append((spec.ri, length))
    # drop consecutive duplicates
    out: List[Tuple[float, float]] = []
    for p in pts:
        if not out or abs(out[-1][0] - p[0]) > 1e-9 or abs(out[-1][1] - p[1]) > 1e-9:
            out.append(p)
    return out, (ta or tb or {})


class PipeBase(PipingPart):
    """Common body of the straight-pipe parts."""

    def _build(
        self, spec: PipeSpec, length: float, end: str, end_b: Optional[str] = None
    ):
        prep_a = str(end).upper()
        prep_b = str(end_b or end).upper()
        for prep in (prep_a, prep_b):
            if prep not in END_PREPS:
                raise PipingError(
                    f"{type(self).__name__}: end {prep!r}; choose BW, PE or THD"
                )
            if prep == "THD" and spec.nps not in NPT_SIZES:
                raise UnknownSchedule(
                    f"{type(self).__name__}: NPT (ASME B1.20.1) has no size {spec.nps}"
                )
            if prep == "BW" and spec.system in ("copper", "PVC"):
                raise PipingError(
                    f"{type(self).__name__}: {spec.system} is not butt-welded; use end='PE'"
                )
        length = float(length)
        min_len = 2.0 * max(spec.wall, 2.0)
        if length <= min_len:
            raise PipingError(
                f"{type(self).__name__}: length {length:g} mm is too short for its end preps"
            )
        self.spec = spec
        self.length = length
        self.end_preps = (prep_a, prep_b)
        profile, thread = pipe_profile(spec, length, prep_a, prep_b)
        self.profile = profile
        self.thread = thread or None
        g.revolve_z(self, profile)
        self.solid_volume = g.revolved_polygon_volume(profile)
        common = dict(nps=spec.nps, schedule=spec.schedule, od=spec.od)
        self._end(
            "end_a",
            (0, 0, 0),
            (0, 0, -1),
            (1, 0, 0),
            end=prep_a,
            gender="male" if prep_a == "THD" else None,
            **common,
        )
        self._end(
            "end_b",
            (0, 0, length),
            (0, 0, 1),
            (1, 0, 0),
            end=prep_b,
            gender="male" if prep_b == "THD" else None,
            **common,
        )
        g.anchor(self, "axis", (0, 0, 0), (0, 0, 1), (1, 0, 0))
        self.paint(COLORS.get(spec.material, COLORS["carbon steel"]))

    def describe(self) -> str:
        return (
            f"{self.spec.describe()} x {self.length:g} mm ({'/'.join(self.end_preps)})"
        )

    def __bom__(self) -> Dict[str, Any]:
        record = super().__bom__()
        record.update(procurement="stock", stock=self.spec.describe(), cut_length=round(self.length, 1))
        return record

    @property
    def plain_volume(self) -> float:
        """(OD^2 - ID^2) * pi / 4 * L: the volume before end preparation."""
        return g.pipe_volume(self.spec.od, self.spec.id, self.length)

    def __checks__(self):
        return []


@part(
    category="Piping/Pipe",
    name="Steel pipe (ASME)",
    standard="ASME B36.10M / B36.19M, ends ASME B16.25 / B1.20.1",
    description="Wrought steel pipe NPS 1/8-24, schedules 5S-XXS, bevelled, plain or NPT-threaded ends.",
    configurations={
        "NPS 2 Sch 40 x 1 m": dict(nps="2", schedule="40", length=1000),
        "NPS 4 Sch 80 x 2 m": dict(nps="4", schedule="80", length=2000),
        "NPS 1 Sch 80 threaded": dict(nps="1", schedule="80", length=500, end="THD"),
    },
    example={"nps": "2", "schedule": "40", "length": 1000},
)
class Pipe(PipeBase):
    """ASME B36.10M / B36.19M steel pipe.

    Example::

        from cadbuildr.stdlib.piping import Pipe

        Pipe(nps="2", schedule="40", length=1000)

    Other interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, 0),
    facing -Z.

    Args:
        nps: nominal pipe size.
        schedule: wall schedule (5S, 10S, 10, 40, 80, 160, XXS, STD, XS, 40S, 80S).
        length: length along +Z, end face to end face (mm).
        end: end preparation at both ends: BW (bevel), PE (plain) or THD (NPT).
        end_b: a different preparation at ``end_b`` (default: same as ``end``).
        material: carbon steel or stainless steel.
    """

    def __init__(
        self,
        nps: OneOf[list(STEEL_PIPE)] = "2",
        schedule: OneOf[list(SCHEDULES)] = "40",
        length: Num(min=20, max=12000, step=10) = 1000.0,
        end: OneOf[list(END_PREPS)] = "BW",
        end_b: Optional[str] = None,
        material: OneOf[["carbon steel", "stainless steel"]] = "carbon steel",
    ):
        spec = pipe_spec(nps, schedule, material)
        self._setup(standard=spec.standard, material=spec.material)
        self._build(spec, length, end, end_b)


@part(
    category="Piping/Pipe",
    name="Steel tube (EN 10220)",
    standard="EN 10220 / ISO 4200 (series 1), ends ASME B16.25",
    description="Metric seamless / welded steel tube DN 10-600 with EN 10220 preferred walls.",
    example={"dn": 50, "wall": 2.9, "length": 1000},
)
class ENPipe(PipeBase):
    """EN 10220 / ISO 4200 series-1 steel tube.

    Example::

        from cadbuildr.stdlib.piping import ENPipe

        ENPipe(dn=50, length=1000.0, end="BW")

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, 0), facing -Z;
    ``end_b`` PipeEnd at (0, 0, 1000), facing +Z.

    Args:
        dn: nominal size DN.
        wall: wall thickness (mm), an EN 10220 preferred value (default: the commonly stocked wall).
        length: length along +Z (mm).
        end: BW or PE.
    """

    def __init__(
        self,
        dn: OneOf[list(EN_PIPE)] = 50,
        wall: Optional[float] = None,
        length: Num(min=20, max=12000, step=10) = 1000.0,
        end: OneOf[["BW", "PE"]] = "BW",
    ):
        spec = en_spec(dn, wall)
        self._setup(standard=spec.standard, material=spec.material)
        self._build(spec, length, end)


@part(
    category="Piping/Pipe",
    name="Copper water tube (ASTM B88)",
    standard="ASTM B88",
    description="Seamless copper water tube 1/4-6, types K, L and M, plain ends for sweat / press fittings.",
    example={"size": "1", "type": "L", "length": 1000},
)
class CopperTube(PipeBase):
    """ASTM B88 copper water tube (OD = nominal + 1/8 in).

    Example::

        from cadbuildr.stdlib.piping import CopperTube

        CopperTube(size="1", type="L", length=1000.0)

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, 0), facing -Z;
    ``end_b`` PipeEnd at (0, 0, 1000), facing +Z.

    Args:
        size: nominal tube size.
        type: wall type K (thick), L or M (thin).
        length: length along +Z (mm).
    """

    def __init__(
        self,
        size: OneOf[list(COPPER_TUBE)] = "1",
        type: OneOf[["K", "L", "M"]] = "L",  # noqa: A002
        length: Num(min=20, max=6000, step=10) = 1000.0,
    ):
        spec = copper_spec(size, type)
        self._setup(standard=spec.standard, material=spec.material)
        self._build(spec, length, "PE")


@part(
    category="Piping/Pipe",
    name="PVC pipe (ASTM D1785)",
    standard="ASTM D1785",
    description="PVC pressure pipe NPS 1/8-24, schedule 40 or 80, plain (solvent-weld) or NPT ends.",
    example={"nps": "2", "schedule": "40", "length": 1000},
)
class PVCPipe(PipeBase):
    """ASTM D1785 PVC pipe (steel-pipe OD, schedule 40 / 80 minimum walls).

    Example::

        from cadbuildr.stdlib.piping import PVCPipe

        PVCPipe(nps="2", schedule="40", length=1000.0)

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, 0), facing -Z;
    ``end_b`` PipeEnd at (0, 0, 1000), facing +Z.

    Args:
        nps: nominal pipe size.
        schedule: 40 or 80.
        length: length along +Z (mm).
        end: PE (solvent-weld) or THD (NPT, schedule 80 only per D1785 practice).
    """

    def __init__(
        self,
        nps: OneOf[list(PVC_PIPE)] = "2",
        schedule: OneOf[["40", "80"]] = "40",
        length: Num(min=20, max=6000, step=10) = 1000.0,
        end: OneOf[["PE", "THD"]] = "PE",
    ):
        spec = pvc_spec(nps, schedule)
        if str(end).upper() == "THD" and spec.schedule != "80":
            raise UnknownSchedule(
                "PVCPipe: threading schedule 40 PVC is not allowed (ASTM D1785 / F1498 "
                "practice); use schedule 80"
            )
        self._setup(standard=spec.standard, material=spec.material)
        self._build(spec, length, end)


def straight_length_volume(spec: PipeSpec, length: float) -> float:
    return g.pipe_volume(spec.od, spec.id, length)


def arc_length(radius: float, angle_deg: float) -> float:
    return radius * math.radians(angle_deg)
