"""O-rings and their grooves (glands): AS568 sizes, ISO 3601 sections, gland design.

::

    oring("AS568-010")                 # ORing(id=6.07, cs=1.78)
    gland(1.78, "static_radial")       # Gland(depth=1.388, width=2.6, squeeze=22 %, fill=70 %)
    piston_groove(bore=20, cs=1.78)    # groove Ø + the AS568 ring that stretches 0-5 % onto it (2 % target)
    gland(2.62, "dynamic_radial")      # Parker 5-2 row: depth 2.26, width 3.62, squeeze 13.7 %
    rod_groove(rod=16, cs=2.62)        # rod (housing) gland: groove Ø = rod + 2 L, AS568-114 on the rod
    lip_seal_housing(30, 47, 7)        # DIN 3760: bore H8, shaft h11, Ra, hardness
    mechanical_seal(20, "K")           # EN 12756 envelope: d1 20, l1K 37.5 ± 1.5

Sources: AS568 (aerospace size standard, inch ID x cross-section; the dash
numbers here are the common -0xx, -1xx, -2xx, -3xx rings), ISO 3601-1 metric
cross-sections, and the usual gland design rules (Parker O-Ring Handbook ORD
5700): squeeze 15-30 % static radial, 10-20 % dynamic, 20-35 % face seal;
gland fill <= 85 % (design for ~70-75 %); installed stretch on the groove 0-5 % (target 2 %).
Grooves are modelled at the nominal; apply ISO 286 / Parker tolerances on top.

Dynamic (reciprocating) glands follow Parker O-Ring Handbook ORD 5700
Design Chart 5-2 per cross-section — squeeze, gland depth, diametral
clearance and groove width with 0 / 1 / 2 back-up rings [S70] — not one band
for every section.
Radial lip seals: DIN 3760 housing bore H8, shaft h11, Ra and hardness
[S65][S66][S67]. Mechanical seals: the EN 12756 envelope (shaft d1 and
fitting length l1K / l1N) from the EagleBurgmann MG1/MG12/MG13 datasheet
[S61] (§4.4).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from ._common import StandardsError, UnknownSize, lookup

__all__ = [
    "AS568",
    "DIN3760",
    "EN12756",
    "GLAND_RULES",
    "ISO3601_SECTIONS",
    "PARKER_5_2",
    "Gland",
    "LipSealHousing",
    "MechanicalSeal",
    "ORing",
    "PistonGroove",
    "RodGroove",
    "UnknownSealDimension",
    "dynamic_gland_row",
    "gland",
    "lip_seal_housing",
    "mechanical_seal",
    "oring",
    "piston_groove",
    "rod_groove",
]

INCH = 25.4


# AS568 dash number -> (inside diameter in, cross-section in). From -011 / -110
# / -210 the IDs step by 1/16 in, from -325 by 1/8 in (AS568 size table).
def _r3(x: float) -> float:
    return float(f"{x + 1e-9:.3f}")


# fmt: off
AS568: Dict[str, Tuple[float, float]] = {
    **{f"AS568-{n:03d}": (i, 0.070) for n, i in
       ((4, 0.070), (5, 0.101), (6, 0.114), (7, 0.145), (8, 0.176), (9, 0.208), (10, 0.239))},
    **{f"AS568-{n:03d}": (_r3(0.301 + (n - 11) * 0.0625), 0.070) for n in range(11, 29)},
    **{f"AS568-{n:03d}": (i, 0.103) for n, i in
       ((104, 0.112), (105, 0.143), (106, 0.174), (107, 0.206), (108, 0.237), (109, 0.299))},
    **{f"AS568-{n:03d}": (_r3(0.362 + (n - 110) * 0.0625), 0.103) for n in range(110, 126)},
    **{f"AS568-{n:03d}": (_r3(0.734 + (n - 210) * 0.0625), 0.139) for n in range(210, 223)},
    **{f"AS568-{n:03d}": (_r3(1.475 + (n - 325) * 0.125), 0.210) for n in range(325, 331)},
}

# fmt: on
# ISO 3601-1 metric cross-sections (mm) in common supply.
ISO3601_SECTIONS: Tuple[float, ...] = (
    1.0,
    1.5,
    1.78,
    2.0,
    2.5,
    2.62,
    3.0,
    3.53,
    4.0,
    5.33,
    7.0,
)

# application -> (min squeeze, design squeeze, max squeeze).
# "dynamic_radial" is only the envelope of the Parker 5-2 rows (8 % .. 25 %);
# gland() uses the row for the cross-section (PARKER_5_2), never this band.
GLAND_RULES: Dict[str, Tuple[float, float, float]] = {
    "static_radial": (0.15, 0.22, 0.30),
    "dynamic_radial": (0.08, 0.135, 0.25),
    "face": (0.20, 0.25, 0.35),
}


@dataclass(frozen=True)
class DynamicGlandRow:
    """One Parker Design Chart 5-2 row (industrial reciprocating), mm.

    ``depth`` and the groove ``widths`` (0 / 1 / 2 back-up rings) are
    (min, max) ranges; ``squeeze`` is Parker's (min, max) fraction;
    ``clearance`` the diametral clearance range."""

    dash: str
    cs: float
    depth: Tuple[float, float]
    squeeze: Tuple[float, float]
    clearance: Tuple[float, float]
    widths: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]


def _in(*v: float) -> Tuple[float, ...]:
    return tuple(round(x * INCH, 3) for x in v)


# Parker ORD 5700 Design Chart 5-2, inch values [S70]; mm = x 25.4.
# fmt: off
PARKER_5_2: Tuple[DynamicGlandRow, ...] = tuple(
    DynamicGlandRow(dash, round(cs * INCH, 3), _in(*depth), sq, _in(*cl),
                    (_in(*w0), _in(*w1), _in(*w2)))
    for dash, cs, depth, sq, cl, w0, w1, w2 in (
        ("006-012", 0.070, (0.055, 0.057), (0.15, 0.25), (0.002, 0.005),
         (0.093, 0.098), (0.138, 0.143), (0.205, 0.210)),
        ("104-116", 0.103, (0.088, 0.090), (0.10, 0.17), (0.002, 0.005),
         (0.140, 0.145), (0.171, 0.176), (0.238, 0.243)),
        ("201-222", 0.139, (0.121, 0.123), (0.09, 0.16), (0.003, 0.006),
         (0.187, 0.192), (0.208, 0.213), (0.275, 0.280)),
        ("309-349", 0.210, (0.185, 0.188), (0.08, 0.14), (0.003, 0.006),
         (0.281, 0.286), (0.311, 0.316), (0.410, 0.415)),
        ("425-460", 0.275, (0.237, 0.240), (0.11, 0.16), (0.004, 0.007),
         (0.375, 0.380), (0.408, 0.413), (0.538, 0.543)),
    )
)
# fmt: on
#: Groove surface finish (µin RMS): 32 without back-up rings, 63 with [S70].
DYNAMIC_FINISH_RMS = {0: 32, 1: 63, 2: 63}
#: Groove side-wall angle range (deg) [S70].
GROOVE_WALL_ANGLE = (0.0, 5.0)
#: Static glands need back-up rings above this pressure (bar) [S72]; the
#: dynamic threshold is in Parker's chart notes, not extracted (unknown).
STATIC_BACKUP_ABOVE_BAR = 103.5


def dynamic_gland_row(cs: float) -> DynamicGlandRow:
    """The Parker 5-2 row for cross-section ``cs`` (mm, ±0.05): 1.78, 2.62,
    3.53, 5.33 or 6.99. Other sections raise :class:`UnknownSize`."""
    for row in PARKER_5_2:
        if abs(row.cs - float(cs)) <= 0.05:
            return row
    raise UnknownSize(
        f"No Parker 5-2 dynamic row for cross-section {cs:g} mm; choose from "
        + ", ".join(f"{r.cs:g}" for r in PARKER_5_2)
    )


MAX_FILL = 0.85
STRETCH = (0.0, 0.05)  # installed stretch on the groove; 2 % is the target
STRETCH_TARGET = 0.02


@dataclass(frozen=True)
class ORing:
    """An O-ring: inside diameter ``id`` and cross-section ``cs`` (mm)."""

    name: str
    id: float
    cs: float

    @property
    def od(self) -> float:
        return round(self.id + 2 * self.cs, 3)


def oring(name: str) -> ORing:
    """An AS568 ring by dash number ("AS568-010", "010" or "-010")."""
    key = str(name).strip().upper().replace("AS568", "").lstrip("-").strip()
    id_in, cs_in = lookup(AS568, f"AS568-{key.zfill(3)}", "AS568 O-ring")
    return ORing(
        f"AS568-{key.zfill(3)}", round(id_in * INCH, 3), round(cs_in * INCH, 3)
    )


@dataclass(frozen=True)
class Gland:
    """A rectangular O-ring groove for cross-section ``cs`` (mm)."""

    cs: float
    application: str
    depth: float
    width: float
    squeeze: float
    fill: float
    backups: int = 0
    clearance: Optional[float] = None  # max diametral clearance (dynamic)
    finish_rms: Optional[int] = None  # groove finish, µin RMS (dynamic)


def gland(
    cs: float,
    application: str = "static_radial",
    *,
    squeeze: Optional[float] = None,
    fill: float = 0.70,
    backups: int = 0,
) -> Gland:
    """Groove depth (radial wall) and width for an O-ring of cross-section ``cs``.

    Static / face: ``depth = cs (1 - squeeze)``, ``width`` from the gland
    fill (ring section area / groove area).

    ``"dynamic_radial"``: the Parker 5-2 row for ``cs`` [S70] — gland depth
    and groove width (with ``backups`` = 0 / 1 / 2 back-up rings) at the
    middle of Parker's ranges, squeeze = 1 - depth / cs; an explicit
    ``squeeze`` must sit in that row's range and sets the depth instead.

    Raises when ``squeeze`` or ``fill`` leaves the rules."""
    cs = float(cs)
    if application == "dynamic_radial":
        return _dynamic_gland(cs, squeeze, backups)
    if backups:
        raise StandardsError(
            "back-up ring widths are tabulated for dynamic_radial glands only (Parker 5-2)"
        )
    lo, design, hi = lookup(GLAND_RULES, application, "O-ring application")
    sq = design if squeeze is None else float(squeeze)
    if not lo <= sq <= hi:
        raise StandardsError(
            f"{application}: squeeze {sq:.0%} outside {lo:.0%}..{hi:.0%} (Parker ORD 5700)"
        )
    if not 0.4 <= fill <= MAX_FILL:
        raise StandardsError(f"gland fill {fill:.0%} outside 40 %..{MAX_FILL:.0%}")
    depth = cs * (1.0 - sq)
    width = (math.pi * cs * cs / 4.0) / (depth * fill)
    return Gland(cs, application, round(depth, 3), round(width, 2), sq, fill)


def _dynamic_gland(cs: float, squeeze: Optional[float], backups: int) -> Gland:
    lo, hi = GLAND_RULES["dynamic_radial"][0], GLAND_RULES["dynamic_radial"][2]
    if squeeze is not None and not lo <= float(squeeze) <= hi:
        raise StandardsError(
            f"dynamic_radial: squeeze {float(squeeze):.0%} outside every Parker 5-2 row"
            f" ({lo:.0%}..{hi:.0%})"
        )
    row = dynamic_gland_row(cs)
    if backups not in (0, 1, 2):
        raise StandardsError(f"backups must be 0, 1 or 2 (Parker 5-2), got {backups!r}")
    if squeeze is None:
        depth = sum(row.depth) / 2.0
        sq = 1.0 - depth / cs
    else:
        sq = float(squeeze)
        if not row.squeeze[0] <= sq <= row.squeeze[1]:
            raise StandardsError(
                f"dynamic_radial cs {cs:g}: squeeze {sq:.0%} outside"
                f" {row.squeeze[0]:.0%}..{row.squeeze[1]:.0%} (Parker 5-2)"
            )
        depth = cs * (1.0 - sq)
    width = sum(row.widths[backups]) / 2.0
    fill = (math.pi * cs * cs / 4.0) / (depth * width)
    return Gland(
        cs,
        "dynamic_radial",
        round(depth, 3),
        round(width, 3),
        round(sq, 4),
        round(fill, 3),
        backups,
        row.clearance[1],
        DYNAMIC_FINISH_RMS[backups],
    )


@dataclass(frozen=True)
class PistonGroove:
    """A piston (male) gland in a ``bore``: groove-bottom diameter and the ring."""

    bore: float
    groove_d: float
    gland: Gland
    ring: ORing
    stretch: float


def piston_groove(
    bore: float, cs: float = 1.78, application: str = "static_radial"
) -> PistonGroove:
    """Piston groove for ``bore`` (mm) with an AS568 ring of section ``cs`` (mm):
    groove Ø = bore - 2 x gland depth, ring = the AS568 size that stretches
    0-5 % onto the groove (closest to 2 % wins)."""
    g = gland(cs, application)
    groove_d = round(float(bore) - 2.0 * g.depth, 3)
    best = None
    for name in AS568:
        ring = oring(name)
        if abs(ring.cs - float(cs)) > 0.02:
            continue
        stretch = groove_d / ring.id - 1.0
        if STRETCH[0] <= stretch <= STRETCH[1] and (
            best is None
            or abs(stretch - STRETCH_TARGET) < abs(best[1] - STRETCH_TARGET)
        ):
            best = (ring, stretch)
    if best is None:
        raise StandardsError(
            f"No AS568 ring of section {cs:g} mm stretches 0-5 % onto a {groove_d:g} mm groove"
            f" (bore {bore:g} mm); pick another section or a metric ISO 3601 ring"
        )
    return PistonGroove(float(bore), groove_d, g, best[0], round(best[1], 4))


@dataclass(frozen=True)
class RodGroove:
    """A rod (female, in the housing bore) gland around a ``rod``: groove
    bottom diameter, the gland and the ring that sits on the rod."""

    rod: float
    groove_d: float
    gland: Gland
    ring: ORing
    stretch: float


def rod_groove(rod: float, cs: float = 2.62, backups: int = 0) -> RodGroove:
    """Reciprocating rod gland for ``rod`` (mm) with an AS568 ring of section
    ``cs``: Parker 5-2 dynamic gland [S70], groove Ø = rod + 2 x depth (map
    §6.3 a), groove width for ``backups`` back-up rings. The ring is the
    AS568 size that stretches 0-5 % onto the rod, closest to 2 % (stdlib's
    installed-stretch rule applied to the rod; Parker's own rod-ring
    selection is not in the map)."""
    g = gland(cs, "dynamic_radial", backups=backups)
    groove_d = round(float(rod) + 2.0 * g.depth, 3)
    best = None
    for name in AS568:
        ring = oring(name)
        if abs(ring.cs - float(cs)) > 0.05:
            continue
        stretch = float(rod) / ring.id - 1.0
        if STRETCH[0] <= stretch <= STRETCH[1] and (
            best is None
            or abs(stretch - STRETCH_TARGET) < abs(best[1] - STRETCH_TARGET)
        ):
            best = (ring, stretch)
    if best is None:
        raise StandardsError(
            f"No AS568 ring of section {cs:g} mm stretches 0-5 % onto a {rod:g} mm rod;"
            " pick another section or a metric ISO 3601 ring"
        )
    return RodGroove(float(rod), groove_d, g, best[0], round(best[1], 4))


class UnknownSealDimension(StandardsError):
    """A seal dimension the sources do not give (paywalled standard tables)."""


# DIN 3760 / ISO 6194 radial lip seal installation [S65][S66][S67].
DIN3760 = {
    "housing_bore": "H8",  # press fit of metric seals [S66][S67]
    "shaft": "h11",  # [S65][S67]
    "housing_ra": (1.6, 6.3),  # µm [S66]
    "shaft_ra": (0.2, 0.8),  # µm [S66]
    "shaft_rz": (1.0, 4.0),  # µm [S66]
    "shaft_hrc_min": 45,  # plunge-ground, no lead [S67]
}


@dataclass(frozen=True)
class LipSealHousing:
    """A DIN 3760 lip seal ``d`` x ``D`` x ``b``: housing bore and shaft
    limits (ISO 286) and the surface / hardness requirements."""

    d: float
    D: float
    b: float
    bore_min: float
    bore_max: float
    shaft_min: float
    shaft_max: float
    housing_ra: Tuple[float, float]
    shaft_ra: Tuple[float, float]
    shaft_rz: Tuple[float, float]
    shaft_hrc_min: int


def lip_seal_housing(d: float, D: float, b: float) -> LipSealHousing:
    """Housing and shaft spec for a radial lip seal on shaft ``d`` in bore
    ``D``, width ``b`` (mm). The DIN 3760 size series (d x D x b) is
    paywalled (unknown): take the three numbers from the seal's catalogue.
    Bore H8, shaft h11, housing Ra 1.6-6.3, shaft Ra 0.2-0.8 / Rz 1-4,
    shaft >= 45 HRC [S65][S66][S67]."""
    from .fits import tolerance

    d, D, b = float(d), float(D), float(b)
    if not 0 < d < D or b <= 0:
        raise StandardsError(
            f"lip seal {d:g} x {D:g} x {b:g}: need 0 < d < D and b > 0"
        )
    bore = tolerance(DIN3760["housing_bore"], D)
    shaft = tolerance(DIN3760["shaft"], d)
    return LipSealHousing(
        d,
        D,
        b,
        round(bore.min, 4),
        round(bore.max, 4),
        round(shaft.min, 4),
        round(shaft.max, 4),
        DIN3760["housing_ra"],
        DIN3760["shaft_ra"],
        DIN3760["shaft_rz"],
        DIN3760["shaft_hrc_min"],
    )


# EN 12756 fitting lengths, EagleBurgmann MG1/MG12/MG13 datasheet [S61]:
# d1 -> (l1K, l1N, da). ``da``: the datasheet's largest rotating-unit
# diameter column (column read from the 2020 PDF table header; its drawing
# meaning is EagleBurgmann's nomenclature, not checked against the figure).
# fmt: off
EN12756: Dict[float, Tuple[float, float, float]] = {
    10: (32.5, 40, 22.5), 12: (32.5, 40, 25.0), 14: (35.0, 40, 28.5),
    16: (35.0, 40, 28.5), 18: (37.5, 45, 32.0), 20: (37.5, 45, 37.0),
    22: (37.5, 45, 37.0), 24: (40.0, 50, 42.5), 25: (40.0, 50, 42.5),
    28: (42.5, 50, 49.0), 30: (42.5, 50, 49.0), 32: (42.5, 55, 53.5),
    35: (42.5, 55, 57.0), 38: (45.0, 55, 59.0), 40: (45.0, 55, 62.0),
    45: (45.0, 60, 68.0), 50: (47.5, 60, 74.0),
}
# fmt: on
# d1 upper bound (mm) -> axial fitting-length tolerance ± (mm) [S61]
EN12756_AXIAL_TOL = ((12, 0.5), (18, 1.0), (26, 1.5), (100, 2.0))


@dataclass(frozen=True)
class MechanicalSeal:
    """EN 12756 mechanical seal envelope on shaft ``d1``: fitting ``length``
    (l1K short / l1N normal) ± ``axial_tol`` from the seat face, and the
    largest rotating diameter ``da`` [S61]. The seat OD and the seal
    chamber bore are not in the sources (ISO 3069 is paywalled):
    :attr:`chamber_bore` raises."""

    d1: float
    series: str  # "K" | "N"
    length: float
    axial_tol: float
    da: float

    @property
    def chamber_bore(self) -> float:
        raise UnknownSealDimension(
            f"EN 12756 / ISO 3069 seal-chamber bore for d1 {self.d1:g} is not in the"
            " sources; size it from the seal maker's drawing (it must clear"
            f" da = {self.da:g} mm)"
        )


def mechanical_seal(d1: float, series: str = "K") -> MechanicalSeal:
    """EN 12756 envelope for shaft ``d1`` (10 .. 50 mm, tabulated sizes) and
    fitting-length series ``"K"`` (short, l1K) or ``"N"`` (normal, l1N)."""
    key = float(d1)
    if key not in EN12756:
        raise UnknownSize(
            f"No EN 12756 row for d1 {d1:g} mm; choose from "
            + ", ".join(f"{k:g}" for k in EN12756)
        )
    s = str(series).upper()
    if s not in ("K", "N"):
        raise StandardsError(
            f"EN 12756 series {series!r}: choose 'K' (l1K) or 'N' (l1N)"
        )
    l1k, l1n, da = EN12756[key]
    tol = next(t for top, t in EN12756_AXIAL_TOL if key <= top)
    return MechanicalSeal(key, s, l1k if s == "K" else float(l1n), tol, da)
