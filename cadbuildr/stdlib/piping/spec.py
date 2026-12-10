"""``PipeSpec``: one pipe size + wall, from whichever standard it comes from."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from .errors import UnknownSchedule, UnknownSize
from .tables.pipe import (
    COPPER_TUBE,
    DENSITY,
    EN_PIPE,
    EN_WALLS,
    PVC_PIPE,
    STEEL_PIPE,
)
from .tables.sizes import DN_OF_NPS, canonical_nps, nps_value

__all__ = ["PipeSpec", "copper_spec", "en_spec", "pipe_spec", "pvc_spec"]


@dataclass(frozen=True)
class PipeSpec:
    """Size and wall of a pipe (mm). ``nps`` is the key every fitting table
    uses (``'2'``, ``'1-1/2'``; ``'DN50'`` for EN tube); ``schedule`` is the
    schedule (``'40'``, ``'XS'``...), the copper type (``'L'``) or the EN
    wall (``'3.6'``)."""

    system: str  # "ASME", "EN", "copper", "PVC"
    nps: str
    schedule: str
    od: float
    wall: float
    material: str
    standard: str

    @property
    def id(self) -> float:
        return self.od - 2.0 * self.wall

    @property
    def ri(self) -> float:
        return self.id / 2.0

    @property
    def ro(self) -> float:
        return self.od / 2.0

    @property
    def density(self) -> float:
        return DENSITY[self.material]

    @property
    def nominal(self) -> float:
        """Nominal size as a number (inches for NPS / copper, DN / 25 for EN)."""
        if self.system == "EN":
            return int(self.nps[2:]) / 25.0
        return nps_value(self.nps)

    def describe(self) -> str:
        if self.system == "EN":
            return f"{self.nps} {self.od:g} x {self.wall:g}"
        if self.system == "copper":
            return f"{self.nps} Type {self.schedule} copper"
        return f"NPS {self.nps} Sch {self.schedule}"


def pipe_spec(
    nps: Any = "2", schedule: Any = "40", material: str = "carbon steel"
) -> PipeSpec:
    """ASME B36.10M / B36.19M steel pipe."""
    key = canonical_nps(nps, table=STEEL_PIPE, owner="pipe_spec")
    row = STEEL_PIPE[key]
    sch = str(schedule).upper().replace("SCH", "").strip()
    if sch not in row or sch == "OD":
        options = [k for k in row if k != "OD"]
        raise UnknownSchedule(
            f"pipe_spec: NPS {key} has no schedule {schedule!r} in ASME "
            f"B36.10M / B36.19M; choose from {', '.join(options)}"
        )
    if material not in ("carbon steel", "stainless steel"):
        raise UnknownSchedule(
            f"pipe_spec: material {material!r}; choose carbon steel or stainless steel"
        )
    std = (
        "ASME B36.19M"
        if sch.endswith("S") and sch not in ("XS", "XXS")
        else "ASME B36.10M"
    )
    return PipeSpec("ASME", key, sch, row["OD"], row[sch], material, std)


def en_spec(dn: Any = 50, wall: Optional[float] = None) -> PipeSpec:
    """EN 10220 / ISO 4200 series-1 steel tube; ``wall`` from the EN 10220
    preferred list, inside the range that OD is made in (default: the
    commonly stocked wall)."""
    try:
        key = int(str(dn).upper().replace("DN", "").strip())
    except ValueError:
        key = None
    if key not in EN_PIPE:
        raise UnknownSize(
            f"en_spec: no DN {dn!r} in EN 10220 series 1; choose from "
            f"{', '.join(str(k) for k in EN_PIPE)}"
        )
    od, wmin, wmax, typical = EN_PIPE[key]
    w = typical if wall is None else float(wall)
    if not any(abs(w - x) < 1e-6 for x in EN_WALLS):
        raise UnknownSchedule(
            f"en_spec: wall {w:g} mm is not an EN 10220 preferred thickness; "
            f"choose from {', '.join(f'{x:g}' for x in EN_WALLS if wmin <= x <= wmax)}"
        )
    if not wmin <= w <= wmax:
        raise UnknownSchedule(
            f"en_spec: EN 10220 makes OD {od:g} mm from {wmin:g} to {wmax:g} mm wall, not {w:g}"
        )
    return PipeSpec(
        "EN", f"DN{key}", f"{w:g}", od, w, "carbon steel", "EN 10220 / ISO 4200"
    )


def copper_spec(size: Any = "1", type: str = "L") -> PipeSpec:  # noqa: A002
    """ASTM B88 copper water tube, types K / L / M."""
    key = (
        str(size)
        if str(size) in COPPER_TUBE
        else canonical_nps(size, table=COPPER_TUBE, owner="copper_spec")
    )
    row = COPPER_TUBE[key]
    t = str(type).upper().replace("TYPE", "").strip()
    if t not in row or t == "OD":
        raise UnknownSchedule(
            f"copper_spec: ASTM B88 gives size {key} in types "
            f"{', '.join(k for k in row if k != 'OD')}, not {type!r}"
        )
    return PipeSpec("copper", key, t, row["OD"], row[t], "copper", "ASTM B88")


def pvc_spec(nps: Any = "2", schedule: Any = "40") -> PipeSpec:
    """ASTM D1785 PVC pipe, schedule 40 / 80."""
    key = canonical_nps(nps, table=PVC_PIPE, owner="pvc_spec")
    sch = str(schedule).upper().replace("SCH", "").strip()
    if sch not in ("40", "80"):
        raise UnknownSchedule(
            f"pvc_spec: ASTM D1785 schedule {schedule!r}; choose 40 or 80"
        )
    row = PVC_PIPE[key]
    return PipeSpec("PVC", key, sch, row["OD"], row[sch], "PVC", "ASTM D1785")


def dn_of(spec: PipeSpec) -> Optional[int]:
    return DN_OF_NPS.get(spec.nps)
