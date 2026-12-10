"""Copper wire by AWG: bare diameter, cross-section, ampacity, silicone OD.

PVC-insulated copper at 30 degC ambient; derate x 0.82 at 31-40 degC
(Engineering ToolBox [S95] https://www.engineeringtoolbox.com/wire-gauges-d_419.html).
Silicone outer diameters are vendor figures where a source exists:
10 AWG 5.0-5.5 mm ([S96] https://pro.maplin.co.uk/products/red-silicone-lead-wire-10awg-1050-0-08mm-price-per-metre ,
[S97] https://www.progressiverc.com/prc-silicone-wire-10-awg.html), 14 AWG 3.4 mm
(SiF 2.5 mm2, [S98] https://www.buerklin.com/en/p/helukabel/insulated-stranded-wires/23705/93F2765/page/2/?view=GRID).
Every other silicone OD, and the whole AWG 7 row, is unknown in the sources
(CADbuildr battery-pack research map §2.6): those lookups raise
:class:`UnknownSize` and ask for the cable datasheet value. Measure the
cable you will actually use before sizing a gland.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from ._common import OutOfRange, StandardsError, UnknownSize


@dataclass(frozen=True)
class Wire:
    """One AWG row. ``amps_single`` = single core in free air, ``amps_3core``
    = up to 3 cores in a cable; ``silicone_od`` = (min, max) mm or None."""

    awg: int
    bare_d: Optional[float]
    area: Optional[float]
    amps_single: Optional[float]
    amps_3core: Optional[float]
    silicone_od: Optional[Tuple[float, float]] = None


AWG: Dict[int, Wire] = {
    w.awg: w
    for w in (
        Wire(4, 5.2, 21.2, 120.0, 70.0),
        Wire(6, 4.1, 13.3, 95.0, 55.0),
        Wire(7, None, None, None, None),  # between 6 and 8: unknown in the sources
        Wire(8, 3.3, 8.3, 75.0, 40.0),
        Wire(10, 2.6, 5.3, 52.0, 30.0, (5.0, 5.5)),
        Wire(12, 2.1, 3.3, 34.0, 20.0),
        Wire(14, 1.6, 2.1, 24.0, 15.0, (3.4, 3.4)),
        Wire(16, 1.3, 1.3, 15.0, 10.0),
        Wire(18, 1.0, 0.82, 9.5, 7.0),
        Wire(20, 0.81, 0.50, 6.0, 5.0),
        Wire(22, 0.64, 0.33, 3.5, 2.0),
    )
}
DERATE_31_40C = 0.82


def wire(awg: int) -> Wire:
    if int(awg) not in AWG:
        raise UnknownSize(f"AWG {awg} not in the wire table; known: {sorted(AWG)}")
    return AWG[int(awg)]


def ampacity(awg: int, cores: int = 1, ambient: float = 30.0) -> float:
    """Continuous current (A) of a PVC copper wire; ``cores`` > 1 uses the
    <= 3-core column; 31-40 degC applies the 0.82 derating [S95]."""
    w = wire(awg)
    a = w.amps_single if cores <= 1 else w.amps_3core
    if a is None:
        raise UnknownSize(
            f"AWG {awg} ampacity is unknown in the sources; use AWG 6 or 8 data"
        )
    if cores > 3:
        raise OutOfRange("the source table covers up to 3 cores")
    if ambient > 40:
        raise OutOfRange("the source derating covers up to 40 degC")
    return round(a * (DERATE_31_40C if ambient > 30 else 1.0), 2)


def wire_for(current: float, cores: int = 1, ambient: float = 30.0) -> int:
    """Thinnest AWG (largest number) whose ampacity covers ``current``."""
    for awg in sorted(AWG, reverse=True):
        try:
            if ampacity(awg, cores, ambient) >= current:
                return awg
        except UnknownSize:
            continue
    raise OutOfRange(f"{current} A is above AWG 4 in the source table")


def silicone_od(awg: int) -> Tuple[float, float]:
    """(min, max) silicone-insulated OD; UnknownSize where no source exists."""
    w = wire(awg)
    if w.silicone_od is None:
        raise UnknownSize(
            f"silicone OD of AWG {awg} is unknown in the sources; measure the cable "
            f"or read its datasheet before choosing a gland"
        )
    return w.silicone_od


__all__ = [
    "AWG",
    "DERATE_31_40C",
    "StandardsError",
    "Wire",
    "ampacity",
    "silicone_od",
    "wire",
    "wire_for",
]
