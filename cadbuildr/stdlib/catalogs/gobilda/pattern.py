"""The goBILDA hole pattern as interfaces and hole helpers.

Published facts (sources in :data:`SOURCES`): the pattern is a grid of
**4 mm holes on an 8 mm grid**, with a **14 mm hole** to seat a bearing; the
four grid holes closest to the bearing hole are clocked; parts carry
threaded holes "on the goBILDA 16 mm pattern" and some also "the 32 mm"; the
system uses **M4** hardware. Channel lengths are ``24 * (holes + 1)`` mm for
every listed SKU, so the 14 mm holes repeat every 24 mm, 24 mm in from each
end.

Named patterns around a pattern centre (the 14 mm hole on a channel),
checked against the goBILDA STEP files (see :func:`channel_face`):

* ``"16"`` — four holes on a 16 mm square, ``(±8, ±8)``;
* ``"16c"`` — the same square clocked 45 deg, ``(±11.31, 0)`` / ``(0, ±11.31)``
  (the hub-style and 1700-mount threaded holes land here);
* ``"32"`` — ``(±16, 0)`` / ``(0, ±16)``, offered by grid plates only (on
  channels the along-face ``±16`` positions are replaced by slots);
* ``"1"`` — a single grid hole (square beams).

Interfaces: a part with **threaded** holes on a pattern carries
``GoBildaPatternTapped(pattern="16")`` on its mounting face; a part with
**through** holes carries ``GoBildaPatternThru(patterns="16,32")`` at each
pattern centre of each face. ``connect`` mates tapped onto thru (a hub on a
channel), or thru onto thru (two channels / a plate on a channel, bolted
through with a nut), face to face, rigid. A pattern the other side does not
have fails the connect with both pattern lists in the message.
"""

from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple

from cadbuildr.foundation.interfaces import Interface, mate_rule

__all__ = [
    "BORE_D",
    "GRID",
    "HOLE_D",
    "M4_TAP_D",
    "BEARING_MODEL",
    "PATTERNS",
    "PITCH",
    "SOURCES",
    "GoBildaPatternTapped",
    "GoBildaPatternThru",
    "grid_points",
    "pattern_points",
]

#: Grid pitch, hole and bearing-hole diameters (mm, published).
GRID = 8.0
HOLE_D = 4.0
BORE_D = 14.0
#: 14 mm hole pitch along a channel (from the published SKU lengths).
PITCH = 24.0
#: M4 tap drill (ISO coarse, 0.7 pitch) for threaded holes.
M4_TAP_D = 3.3
#: BearingSeat / BearingFace model of the 14 mm pattern hole and the 1611
#: flanged bearings that fit it.
BEARING_MODEL = "gobilda-14mm"

#: Named patterns as offsets from the pattern centre (mm).
PATTERNS = {
    "1": ((0.0, 0.0),),
    "16": ((8.0, 8.0), (-8.0, 8.0), (-8.0, -8.0), (8.0, -8.0)),
    "32": ((16.0, 0.0), (0.0, 16.0), (-16.0, 0.0), (0.0, -16.0)),
}

SOURCES = (
    "https://www.gobilda.com/pattern",
    "https://github.com/gamemanual0/gm0/blob/main/source/docs/hardware-components/"
    "kit-and-hardware-guide/gobilda.rst",
)


def _split(patterns: str) -> List[str]:
    return [p.strip() for p in str(patterns or "").split(",") if p.strip()]


class GoBildaPatternThru(Interface):
    """Through holes on the goBILDA grid around a pattern centre (+Z out of
    the face); ``patterns`` = the named patterns present, ``"16,32"``."""

    PARAMS = ("patterns",)
    ROLE = "female"


class GoBildaPatternTapped(Interface):
    """Threaded M4 holes on one goBILDA pattern (+Z out of the mounting face)."""

    PARAMS = ("pattern",)
    ROLE = "male"


@mate_rule(GoBildaPatternTapped, GoBildaPatternThru)
def tapped_on_thru(tapped, thru, ctx):
    """A threaded goBILDA part bolted onto through holes, face to face."""
    ctx.require(
        tapped.pattern in _split(thru.patterns),
        f"goBILDA {tapped.pattern} mm pattern not among the through-hole patterns "
        f"{_split(thru.patterns)} of that face",
    )
    return None


@mate_rule(GoBildaPatternThru, GoBildaPatternThru)
def thru_on_thru(a, b, ctx):
    """Two goBILDA through-hole faces bolted together (screw + nut)."""
    common = set(_split(a.patterns)) & set(_split(b.patterns))
    ctx.require(
        bool(common),
        f"no goBILDA pattern in common: {_split(a.patterns)} vs {_split(b.patterns)}",
    )
    return None


def pattern_points(
    names: Iterable[str], center: Tuple[float, float] = (0.0, 0.0)
) -> List[Tuple[float, float]]:
    cx, cy = center
    out = []
    for name in names:
        if name not in PATTERNS:
            raise ValueError(
                f"unknown goBILDA pattern {name!r}; known: {list(PATTERNS)}"
            )
        out += [(cx + dx, cy + dy) for dx, dy in PATTERNS[name]]
    return out


def grid_points(
    xs: Sequence[float],
    ys: Sequence[float],
    bores: Sequence[Tuple[float, float]] = (),
) -> List[Tuple[float, float]]:
    """Grid holes at every (x, y), minus each bore centre and its four
    nearest (clocked) neighbours."""
    skip = set()
    for bx, by in bores:
        for dx, dy in ((0, 0), (GRID, 0), (-GRID, 0), (0, GRID), (0, -GRID)):
            skip.add((round(bx + dx, 3), round(by + dy, 3)))
    return [(x, y) for x in xs for y in ys if (round(x, 3), round(y, 3)) not in skip]


#: Measured from the goBILDA 1120 / 1121 / 1143 STEP files
#: (https://www.gobilda.com/content/step_files/<sku>.zip, never committed).
#: Around every 14 mm hole -- and around the two "virtual" hole positions at
#: the channel ends -- the grid is reshaped:
#:
#: * the four grid holes nearest the 14 mm hole are gone;
#: * the four holes on the 45 deg-clocked 16 mm square (radius 16 / sqrt 2)
#:   are drilled: across the face as round holes, along the face as short
#:   slots joining the clocked holes of neighbouring 14 mm holes
#:   (u + 11.31 .. u + 12.69);
#: * the four diagonal grid holes (+-8, +-8) are slotted 0.49 mm radially
#:   outward (to +-8.49, +-8.49, the 24 mm circle of the drawing).
CLOCKED_R = 16.0 / 2.0**0.5
DIAG_SLOT = 8.49 - 8.0

PATTERNS["16c"] = (
    (CLOCKED_R, 0.0),
    (0.0, CLOCKED_R),
    (-CLOCKED_R, 0.0),
    (0.0, -CLOCKED_R),
)


def channel_face(
    length: float, stations: Sequence[float], center_v: float, v_room: float
) -> Tuple[
    List[Tuple[float, float]],
    List[Tuple[float, float]],
    List[Tuple[Tuple[float, float], Tuple[float, float]]],
]:
    """``(bores, holes, slots)`` of one goBILDA channel face, in face
    coordinates: ``u`` along the channel (centred, ``-length/2..length/2``),
    ``v`` across it (``center_v`` on the 14 mm holes). ``v_room`` is the
    usable half width (inner wall face); rows of 4 mm holes whose edge does
    not fit are left out. Slots are centre lines (4 mm wide)."""
    half = length / 2.0
    real = list(stations)
    every = [-half] + real + [half]
    cols = [-half + GRID * k for k in range(1, int(round(length / GRID)))]
    r = HOLE_D / 2.0

    def fits(dv: float) -> bool:
        return abs(dv) + r <= v_room + 1e-9

    bores = [(u, center_v) for u in real]
    holes: List[Tuple[float, float]] = []
    slots = []
    for a, b in zip(every, every[1:]):  # along-face clocked slots
        slots.append(((a + CLOCKED_R, center_v), (b - CLOCKED_R, center_v)))
    for u in cols:
        near = min(every, key=lambda st: abs(u - st))
        if abs(abs(u - near) - GRID) < 1e-6 and fits(GRID + DIAG_SLOT):
            sign = 1.0 if u > near else -1.0
            for sv in (-1.0, 1.0):  # diagonal holes slotted outward
                slots.append(
                    (
                        (u, center_v + sv * GRID),
                        (u + sign * DIAG_SLOT, center_v + sv * (GRID + DIAG_SLOT)),
                    )
                )
        if fits(2 * GRID):
            holes += [(u, center_v - 2 * GRID), (u, center_v + 2 * GRID)]
    if fits(2 * GRID):  # across-face clocked holes (only where the 16 mm rows fit)
        for u in real:
            holes += [(u, center_v - CLOCKED_R), (u, center_v + CLOCKED_R)]
    return bores, holes, slots


def channel_face_patterns(v_room: float) -> str:
    """The named patterns every 14 mm hole of such a face offers."""
    return "16,16c" if 2 * GRID + HOLE_D / 2.0 <= v_room + 1e-9 else "16"


def grid_line(span: float, margin: float, center: float = 0.0) -> List[float]:
    """Grid coordinates (8 mm apart, through ``center``) within ``±span/2 -
    margin`` of ``center``."""
    half = span / 2.0 - margin
    n = int(half // GRID + 1e-9)
    return [center + k * GRID for k in range(-n, n + 1)]


def patterns_fitting(
    half_extent_u: float, half_extent_v: float, names: Iterable[str] = ("16", "32")
) -> List[str]:
    """The named patterns whose holes fit inside ``±half_extent`` (hole edge
    included) around a centre."""
    r = HOLE_D / 2.0
    out = []
    for name in names:
        if all(
            abs(dx) + r <= half_extent_u and abs(dy) + r <= half_extent_v
            for dx, dy in PATTERNS[name]
        ):
            out.append(name)
    return out
