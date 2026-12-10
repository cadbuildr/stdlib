"""Steel pipe sizes: ASME B36.10M schedules and the EN metric pipe ODs.

::

    pipe("1", "40")        # PipeSize(NPS 1 Sch 40: OD 33.401, wall 3.378, ID 26.645)
    pipe("2", "STD")       # STD = Sch 40 for NPS 1/8 .. 10
    en_pipe_od(25)         # 33.7 (DN 25, EN 10220 series used by EN 1092-1)

Sources:
- [S74] / [S75] engineersedge Sch 40 / Sch 80 tables: OD and wall in inches
  (mm here = inch x 25.4, exact).
- [S76] NRC copy of B36.10M: the OD is fixed per NPS, the schedule only
  changes the wall; STD = Sch 40 for NPS 1/8 .. 10.
- [S77] wermac EN 1092-1 Type 11 PN16, column E ("outside diameter of
  neck" = the pipe OD it welds to), DN 10 .. 300.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from ._common import StandardsError, lookup

__all__ = [
    "B36_10M",
    "EN_PIPE_OD",
    "PipeSize",
    "en_pipe_od",
    "pipe",
]

INCH = 25.4

# NPS -> (OD in, Sch 40 wall in, Sch 80 wall in)   [S74][S75]
# fmt: off
B36_10M: Dict[str, Tuple[float, float, float]] = {
    "1/8": (0.405, 0.068, 0.095), "1/4": (0.540, 0.088, 0.119),
    "3/8": (0.675, 0.091, 0.126), "1/2": (0.840, 0.109, 0.147),
    "3/4": (1.050, 0.113, 0.154), "1": (1.315, 0.133, 0.179),
    "1-1/4": (1.660, 0.140, 0.191), "1-1/2": (1.900, 0.145, 0.200),
    "2": (2.375, 0.154, 0.218), "2-1/2": (2.875, 0.203, 0.276),
    "3": (3.500, 0.216, 0.300), "4": (4.500, 0.237, 0.337),
    "6": (6.625, 0.280, 0.432), "8": (8.625, 0.322, 0.500),
    "10": (10.750, 0.365, 0.594), "12": (12.750, 0.406, 0.688),
}

# DN -> pipe OD mm, EN 1092-1 weld-neck column E   [S77]
EN_PIPE_OD: Dict[int, float] = {
    10: 17.2, 15: 21.3, 20: 26.9, 25: 33.7, 32: 42.4, 40: 48.3, 50: 60.3,
    65: 76.1, 80: 88.9, 100: 114.3, 125: 139.7, 150: 168.3, 200: 219.1,
    250: 273.0, 300: 323.9,
}
# fmt: on

SCHEDULES = ("40", "80", "STD")
#: NPS sizes for which STD equals Sch 40 [S76].
STD_IS_40 = ("1/8", "1/4", "3/8", "1/2", "3/4", "1", "1-1/4", "1-1/2", "2",
             "2-1/2", "3", "4", "6", "8", "10")  # fmt: skip


@dataclass(frozen=True)
class PipeSize:
    """A steel pipe: outside diameter ``od``, ``wall`` and bore ``id`` (mm)."""

    designation: str
    od: float
    wall: float

    @property
    def id(self) -> float:
        return round(self.od - 2.0 * self.wall, 3)


def _nps_key(nps) -> str:
    key = str(nps).strip().upper().replace("NPS", "").replace('"', "").strip()
    return key.replace(" ", "-")


def pipe(nps, schedule: str = "40") -> PipeSize:
    """ASME B36.10M pipe ``nps`` ("1/2", "1-1/4", "NPS 2") in schedule "40",
    "80" or "STD" (= 40 up to NPS 10 [S76]). Unknown NPS / schedule raise
    :class:`UnknownSize` / :class:`StandardsError` listing the choices."""
    key = _nps_key(nps)
    od_in, w40, w80 = lookup(B36_10M, key, "B36.10M NPS")
    sch = str(schedule).strip().upper().replace("SCH", "").strip()
    if sch == "STD":
        if key not in STD_IS_40:
            raise StandardsError(
                f"NPS {key} STD wall is not Sch 40 and is not in the table; use '40' or '80'"
            )
        sch = "40"
    if sch not in ("40", "80"):
        raise StandardsError(f"schedule {schedule!r}: choose from {list(SCHEDULES)}")
    wall_in = w40 if sch == "40" else w80
    return PipeSize(
        f"NPS {key} Sch {sch}", round(od_in * INCH, 3), round(wall_in * INCH, 3)
    )


def en_pipe_od(dn) -> float:
    """EN metric pipe OD (mm) for nominal size ``dn`` (10 .. 300) [S77]."""
    try:
        key = int(str(dn).upper().replace("DN", "").strip())
    except ValueError:
        raise StandardsError(f"not a DN size: {dn!r}") from None
    return lookup({str(k): v for k, v in EN_PIPE_OD.items()}, key, "EN pipe DN")
