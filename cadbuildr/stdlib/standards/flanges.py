"""Pipe flanges: EN 1092-1 Type 11 weld-neck (PN10 / PN16) and ASME B16.5 Class 150.

::

    flange("EN 1092-1 DN25 PN16")           # OD 115, PCD 85, 4 x M12 in 14 mm holes, 18 thick
    flange("ASME B16.5 NPS 1 Class 150")    # OD 108, BC 79.2, 4 x 1/2 in, RF 50.8
    flange("DN25 PN16")                     # EN is the default for a DN size
    flange_designations()                   # every tabulated flange

The two families never interchange (DN15: PCD 65 vs NPS 1/2: BC 60.5), so a
designation always names its standard and :func:`check_mating` refuses a mix.
PN10 = PN16 up to DN150; from DN200 PN10 has its own row.

Sources:
- [S77] wermac EN 1092-1 Type 11 PN16 (fetched 2026-12-02): A OD, B PCD,
  C raised-face Ø, D neck wall, E neck OD (= pipe OD), F neck Ø at the
  flange, G hole, H raised-face height, K thickness, M overall length,
  N straight weld end, R corner radius; bolt count and size (its bolt table
  confirms M24 for DN250 / 300).
- [S78] wermac EN 1092-1 Type 11 PN10 (fetched 2026-12-02): the DN200 .. 300
  rows; bolts 8 x M20 (DN200) and 12 x M20 (DN250 / 300) from the map.
- [S79] projectmaterials ASME B16.5 Class 150 weld-neck table (OD,
  thickness, RF Ø, bolt circle, bolts, hole) — "Raised face height is
  1.6 mm (1/16 in), included in the thickness value" (fetched 2026-12-02).
  The B16.5 hub (neck) dimensions are not in the source: ``neck`` is None.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from ._common import StandardsError, UnknownSize
from .pipes import B36_10M, INCH

__all__ = [
    "ASME_B16_5_CLASS150",
    "EN1092_PN10",
    "EN1092_PN16",
    "FlangeMismatch",
    "FlangeSpec",
    "check_mating",
    "flange",
    "flange_designations",
]


class FlangeMismatch(StandardsError):
    """Two flanges that do not bolt together (different standard, size or,
    above DN150, PN rating)."""


# DN -> (A, B, C, D, E, F, G, H, K, M, N, R, bolts, bolt)   [S77] PN16
# fmt: off
EN1092_PN16: Dict[int, Tuple] = {
    10: (90, 60, 40, 2.0, 17.2, 28, 14, 2, 16, 35, 6, 4, 4, "M12"),
    15: (95, 65, 45, 2.0, 21.3, 32, 14, 2, 16, 38, 6, 4, 4, "M12"),
    20: (105, 75, 58, 2.3, 26.9, 40, 14, 2, 18, 40, 6, 4, 4, "M12"),
    25: (115, 85, 68, 2.6, 33.7, 46, 14, 2, 18, 40, 6, 4, 4, "M12"),
    32: (140, 100, 78, 2.6, 42.4, 56, 18, 2, 18, 42, 6, 6, 4, "M16"),
    40: (150, 110, 88, 2.6, 48.3, 64, 18, 3, 18, 45, 7, 6, 4, "M16"),
    50: (165, 125, 102, 2.9, 60.3, 74, 18, 3, 18, 45, 8, 6, 4, "M16"),
    65: (185, 145, 122, 2.9, 76.1, 92, 18, 3, 18, 45, 10, 6, 8, "M16"),
    80: (200, 160, 138, 3.2, 88.9, 105, 18, 3, 20, 50, 10, 6, 8, "M16"),
    100: (220, 180, 158, 3.6, 114.3, 131, 18, 3, 20, 52, 12, 8, 8, "M16"),
    125: (250, 210, 188, 4.0, 139.7, 156, 18, 3, 22, 55, 12, 8, 8, "M16"),
    150: (285, 240, 212, 4.5, 168.3, 184, 22, 3, 22, 55, 12, 10, 8, "M20"),
    200: (340, 295, 268, 6.3, 219.1, 235, 22, 3, 24, 62, 16, 10, 12, "M20"),
    250: (405, 355, 320, 6.3, 273.0, 292, 26, 3, 26, 70, 16, 12, 12, "M24"),
    300: (460, 410, 378, 7.1, 323.9, 344, 26, 4, 28, 78, 16, 12, 12, "M24"),
}
# PN10 = PN16 up to DN150 [S77][S78]; own rows from DN200 [S78].
EN1092_PN10: Dict[int, Tuple] = {
    **{dn: row for dn, row in EN1092_PN16.items() if dn <= 150},
    200: (340, 295, 268, 6.3, 219.1, 234, 22, 3, 24, 62, 16, 10, 8, "M20"),
    250: (395, 350, 320, 6.3, 273.0, 292, 22, 3, 26, 68, 16, 12, 12, "M20"),
    300: (445, 400, 370, 7.1, 323.9, 342, 22, 4, 26, 68, 16, 12, 12, "M20"),
}

# NPS -> (OD, thickness incl. RF, RF Ø, bolt circle, bolts, bolt in, hole)   [S79]
ASME_B16_5_CLASS150: Dict[str, Tuple] = {
    "1/2": (89.0, 11.2, 34.9, 60.5, 4, "1/2", 15.7),
    "3/4": (98.5, 12.7, 42.9, 69.9, 4, "1/2", 15.7),
    "1": (108.0, 14.2, 50.8, 79.2, 4, "1/2", 15.7),
    "1-1/4": (117.5, 15.7, 63.5, 88.9, 4, "1/2", 15.7),
    "1-1/2": (127.0, 17.5, 73.2, 98.6, 4, "1/2", 15.7),
    "2": (152.4, 19.1, 92.1, 120.7, 4, "5/8", 19.1),
    "2-1/2": (177.8, 22.4, 104.6, 139.7, 4, "5/8", 19.1),
    "3": (190.5, 23.9, 127.0, 152.4, 4, "5/8", 19.1),
    "4": (228.6, 23.9, 157.2, 190.5, 8, "5/8", 19.1),
    "6": (279.4, 25.4, 215.9, 241.3, 8, "3/4", 22.4),
    "8": (342.9, 28.4, 269.7, 298.5, 8, "3/4", 22.4),
    "10": (406.4, 30.2, 323.9, 362.0, 12, "7/8", 25.4),
    "12": (482.6, 31.8, 381.0, 431.8, 12, "7/8", 25.4),
}
# fmt: on
#: ASME B16.5 Class 150 raised-face height, included in the thickness [S79].
ASME_RF_HEIGHT = 1.6


@dataclass(frozen=True)
class FlangeSpec:
    """One flange row; lengths in mm.

    ``thickness`` is the plate (EN K; ASME thickness *without* the 1.6 mm
    raised face), ``rf_h`` the raised-face height on top of it. ``neck`` is
    the EN weld-neck hub ``(F, M, N, D)`` — Ø at the plate, overall length
    from the gasket face, straight weld end, wall — or None (ASME: not in the
    source)."""

    designation: str
    standard: str  # "EN 1092-1" | "ASME B16.5"
    size: str  # "DN25" | "NPS 1"
    rating: str  # "PN16" | "Class 150"
    od: float
    pcd: float
    bolts: int
    bolt: str  # "M12" | '1/2"'
    hole: float
    thickness: float
    rf_d: float
    rf_h: float
    pipe_od: float
    corner_r: float = 0.0
    neck: Optional[Tuple[float, float, float, float]] = None

    @property
    def bore(self) -> float:
        """Weld-neck bore (EN: pipe OD - 2 D); ASME: the pipe OD (slip-on envelope)."""
        if self.neck is None:
            return self.pipe_od
        return round(self.pipe_od - 2.0 * self.neck[3], 3)

    @property
    def length(self) -> float:
        """Gasket face to weld end (EN M); ASME: plate + raised face."""
        if self.neck is None:
            return round(self.thickness + self.rf_h, 3)
        return float(self.neck[1])

    @property
    def mating_key(self) -> Tuple[str, str, str]:
        """(standard, size, rating class) that must match to bolt up; EN
        PN10 and PN16 share one class up to DN150."""
        rating = self.rating
        if self.standard == "EN 1092-1" and int(self.size[2:]) <= 150:
            rating = "PN10/16"
        return (self.standard, self.size, rating)


_EN = re.compile(r"^\s*(?:EN\s*1092-1\s*)?DN\s*(\d+)\s*(PN\s*\d+)?\s*$", re.I)
_ASME = re.compile(
    r"^\s*(?:ASME\s*)?B16\.5\s*NPS\s*([\d\-/]+)\s*(?:CLASS\s*|#)?(\d+)?\s*$", re.I
)
_ASME_SHORT = re.compile(r"^\s*NPS\s*([\d\-/]+)\s*(?:CLASS\s*|#)?(\d+)?\s*$", re.I)


def _en(dn: int, pn: str) -> FlangeSpec:
    table = {"PN10": EN1092_PN10, "PN16": EN1092_PN16}.get(pn)
    if table is None:
        raise UnknownSize(f"EN 1092-1 {pn} not tabulated; choose from PN10, PN16")
    if dn not in table:
        raise UnknownSize(
            f"EN 1092-1 DN{dn} {pn} not tabulated; choose from DN "
            + ", ".join(str(d) for d in table)
        )
    a, b, c, d, e, f, g, h, k, m, n, r, nb, bolt = table[dn]
    return FlangeSpec(
        f"EN 1092-1 DN{dn} {pn}",
        "EN 1092-1",
        f"DN{dn}",
        pn,
        float(a),
        float(b),
        int(nb),
        bolt,
        float(g),
        float(k),
        float(c),
        float(h),
        float(e),
        float(r),
        (float(f), float(m), float(n), float(d)),
    )


def _asme(nps: str, cls: str) -> FlangeSpec:
    if cls != "150":
        raise UnknownSize(f"ASME B16.5 Class {cls} not tabulated; choose from 150")
    if nps not in ASME_B16_5_CLASS150:
        raise UnknownSize(
            f"ASME B16.5 NPS {nps} not tabulated; choose from NPS "
            + ", ".join(ASME_B16_5_CLASS150)
        )
    od, t, rf, bc, nb, bolt_in, hole = ASME_B16_5_CLASS150[nps]
    return FlangeSpec(
        f"ASME B16.5 NPS {nps} Class 150",
        "ASME B16.5",
        f"NPS {nps}",
        "Class 150",
        od,
        bc,
        nb,
        f'{bolt_in}"',
        hole,
        round(t - ASME_RF_HEIGHT, 3),
        rf,
        ASME_RF_HEIGHT,
        round(B36_10M[nps][0] * INCH, 3),
    )


def flange(designation: str) -> FlangeSpec:
    """A flange by designation: ``"EN 1092-1 DN25 PN16"`` (``"DN25 PN16"``,
    PN16 when omitted) or ``"ASME B16.5 NPS 1 Class 150"`` (``"NPS 1"``,
    Class 150 when omitted). Unknown sizes raise :class:`UnknownSize`
    listing the tabulated ones."""
    s = str(designation).strip()
    m = _EN.match(s)
    if m:
        pn = (m.group(2) or "PN16").upper().replace(" ", "")
        return _en(int(m.group(1)), pn)
    m = _ASME.match(s) or _ASME_SHORT.match(s)
    if m:
        return _asme(m.group(1), m.group(2) or "150")
    raise UnknownSize(
        f"Not a flange designation: {designation!r} (expected 'EN 1092-1 DN25 PN16'"
        " or 'ASME B16.5 NPS 1 Class 150')"
    )


def flange_designations() -> List[str]:
    """Every tabulated flange, EN PN16, EN PN10 (DN200+ only: below it is
    the PN16 row) then ASME Class 150."""
    out = [f"EN 1092-1 DN{dn} PN16" for dn in EN1092_PN16]
    out += [f"EN 1092-1 DN{dn} PN10" for dn in EN1092_PN10 if dn >= 200]
    out += [f"ASME B16.5 NPS {n} Class 150" for n in ASME_B16_5_CLASS150]
    return out


def check_mating(a, b) -> None:
    """Raise :class:`FlangeMismatch` unless flanges ``a`` and ``b`` (specs
    or designations) bolt together."""
    fa = a if isinstance(a, FlangeSpec) else flange(a)
    fb = b if isinstance(b, FlangeSpec) else flange(b)
    if fa.standard != fb.standard:
        raise FlangeMismatch(
            f"{fa.designation} and {fb.designation}: EN 1092-1 and ASME B16.5 flanges"
            " never bolt together (PCD / bolt circle differ); use one standard"
        )
    if fa.mating_key != fb.mating_key:
        raise FlangeMismatch(
            f"{fa.designation} and {fb.designation} do not bolt together"
        )
