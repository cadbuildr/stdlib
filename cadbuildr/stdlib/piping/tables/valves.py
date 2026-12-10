"""ASME B16.10-2017 face-to-face dimensions of flanged (raised face) steel
valves, classes 150 / 300 / 600 (mm), and pipe support spans.

Face-to-face: B16.10 Tables 1, 2 and 3 as republished at
https://www.wermac.org/valves/dim_valves_ff.html, ``dim_valves_ff_300.html``
and ``dim_valves_ff_600.html``. Columns: ``gate`` (solid wedge / double
disc), ``globe`` (globe and lift check), ``check`` (swing check), ``ball``
(long pattern, full bore). Class 600 face-to-face is over the 6.4 mm raised
faces.

Support spans: ASME B31.1-2022 Table 121.5 (suggested maximum span between
supports for standard-wall steel pipe, water service and steam / gas / air
service, interpolated linearly between the listed sizes as the table
allows) and MSS SP-58-2018 Table 4 (copper tube, water service; formerly
MSS SP-69). PVC spans depend on temperature and are left to the
manufacturer's chart (not checked).
"""

from __future__ import annotations

from typing import Dict, Tuple

_FF150 = {
    # NPS: gate, globe, check, ball
    "1/2": (108, 108, 108, 108), "3/4": (117, 117, 117, 117), "1": (127, 127, 127, 127),
    "1-1/4": (140, 140, 140, 140), "1-1/2": (165, 165, 165, 165), "2": (178, 203, 203, 178),
    "2-1/2": (190, 216, 216, 190), "3": (203, 241, 241, 203), "4": (229, 292, 292, 229),
    "5": (254, 356, 356, None), "6": (267, 406, 406, 394), "8": (292, 495, 495, 457),
    "10": (330, 622, 622, 533), "12": (356, 698, 698, 610), "14": (381, 787, 787, 686),
    "16": (406, 914, 914, 762), "18": (432, 978, 978, 864), "20": (457, 978, 978, 914),
    "24": (508, 1295, 1295, 1067),
}  # fmt: skip
_FF300 = {
    "1/2": (140, 152, None, 140), "3/4": (152, 178, None, 152), "1": (165, 203, 216, 165),
    "1-1/4": (178, 216, 229, 178), "1-1/2": (190, 229, 241, 190), "2": (216, 267, 267, 216),
    "2-1/2": (241, 292, 292, 241), "3": (282, 318, 318, 282), "4": (305, 356, 356, 305),
    "5": (381, 400, 400, None), "6": (403, 444, 444, 403), "8": (419, 559, 533, 502),
    "10": (457, 622, 622, 568), "12": (502, 711, 711, 648), "14": (762, None, 838, 762),
    "16": (838, None, 864, 838), "18": (914, None, 978, 914), "20": (991, None, 1016, 991),
    "24": (1143, None, 1346, 1143),
}  # fmt: skip
_FF600 = {
    "1/2": (165, 165, 165, 165), "3/4": (190, 190, 190, 190), "1": (216, 216, 216, 216),
    "1-1/4": (229, 229, 229, 229), "1-1/2": (241, 241, 241, 241), "2": (292, 292, 292, 292),
    "2-1/2": (330, 330, 330, 330), "3": (356, 356, 356, 356), "4": (432, 432, 432, 432),
    "5": (508, 508, 508, None), "6": (559, 559, 559, 559), "8": (660, 660, 660, 660),
    "10": (787, 787, 787, 787), "12": (838, 838, 838, 838), "14": (889, 889, 889, 889),
    "16": (991, 991, 991, 991), "18": (1092, 1092, 1092, 1092), "20": (1194, 1194, 1194, 1194),
    "24": (1397, 1397, 1397, 1397),
}  # fmt: skip

VALVE_KINDS = ("gate", "globe", "check", "ball")

FACE_TO_FACE: Dict[int, Dict[str, Dict[str, float]]] = {
    cls: {
        nps: {k: float(v) for k, v in zip(VALVE_KINDS, row) if v is not None}
        for nps, row in table.items()
    }
    for cls, table in ((150, _FF150), (300, _FF300), (600, _FF600))
}

# ASME B31.1 Table 121.5: NPS (as a number) -> (water m, steam/gas/air m).
B311_SPAN: Tuple[Tuple[float, float, float], ...] = (
    (1.0, 2.1, 2.7),
    (2.0, 3.0, 4.0),
    (3.0, 3.7, 4.6),
    (4.0, 4.3, 5.2),
    (6.0, 5.2, 6.4),
    (8.0, 5.8, 7.3),
    (12.0, 7.0, 9.1),
    (16.0, 8.2, 10.7),
    (20.0, 9.1, 11.9),
    (24.0, 9.8, 12.8),
)

# MSS SP-58 Table 4, copper tube water service: size (number) -> span m.
COPPER_SPAN: Tuple[Tuple[float, float], ...] = (
    (0.25, 1.5), (0.5, 1.5), (0.75, 1.5), (1.0, 1.8), (1.25, 2.1), (1.5, 2.4),
    (2.0, 2.4), (2.5, 2.7), (3.0, 3.0), (3.5, 3.4), (4.0, 3.7), (5.0, 4.0), (6.0, 4.3),
)  # fmt: skip


def _interp(table, x: float, col: int) -> float:
    if x <= table[0][0]:
        return table[0][col]
    for a, b in zip(table, table[1:]):
        if a[0] <= x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return a[col] + t * (b[col] - a[col])
    return table[-1][col]


def max_support_span(nps_number: float, material: str, service: str = "water") -> float:
    """Suggested maximum support span in mm (``None`` for PVC)."""
    if material == "copper":
        return 1000.0 * _interp(COPPER_SPAN, nps_number, 1)
    if material == "PVC":
        return None
    col = 1 if service == "water" else 2
    return 1000.0 * _interp(B311_SPAN, nps_number, col)
