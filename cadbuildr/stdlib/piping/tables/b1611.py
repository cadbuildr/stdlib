"""ASME B16.11-2021 forged fittings, class 3000, NPS 1/2 - 4, MSS SP-83 unions,
and ASME B1.20.1 NPT thread geometry (mm).

* Socket-weld class 3000 (B16.11 Table 5 / 6): socket bore ``B`` (mean of the
  max / min), socket depth ``J`` min, bore ``D`` (mean), socket wall ``C``
  (mean), body wall ``G``, centre to socket bottom ``A90`` / ``A45``,
  coupling laying length ``E`` (socket bottom to socket bottom):
  https://www.wermac.org/fittings/dim_sw_elbows.html, ``dim_sw_tee_cross``,
  ``dim_sw_coupling``.
* Threaded class 3000 (B16.11 Table 7 / 8): min thread length ``B``, band
  OD ``H``, min wall ``G``, centre to end ``A90`` / ``A45``, coupling length
  ``W`` and OD: https://www.wermac.org/fittings/dim_thd_elbows.html,
  ``dim_thd_tees``, ``dim_thd_couplings``.
* Threaded unions MSS SP-83 class 3000: laying length ``L`` and nut size
  ``N`` (https://www.wermac.org/fittings/dim_thd_unions.html).
* NPT: ASME B1.20.1-2013 Table 2. ``E0`` (pitch diameter at the small end of
  the external thread) and ``L2`` (effective thread length) come from the
  standard's own formulas, ``E0 = D - (0.05 D + 1.1) p`` and
  ``L2 = (0.80 D + 6.8) p`` (inches); ``L1`` (hand-tight engagement) is
  tabulated. Thread height ``h = 0.8 p`` (sharp V 0.866 p truncated), taper
  1:16 on the diameter (3.576 deg half angle 1.7899 deg).
"""

from __future__ import annotations

from typing import Dict

from .sizes import IN

SW3000: Dict[str, Dict[str, float]] = {
    # NPS: B, J, D, C, G, A90, A45, E
    k: dict(zip(("B", "J", "D", "C", "G", "A90", "A45", "E"), v))
    for k, v in {
        "1/2": (21.83, 10, 15.8, 4.38, 3.75, 15.5, 11.5, 9.5),
        "3/4": (27.18, 13, 20.95, 4.58, 3.90, 19.5, 12.5, 9.5),
        "1": (33.93, 13, 26.65, 5.35, 4.55, 22.0, 14.0, 13.0),
        "1-1/4": (42.68, 13, 35.05, 5.68, 4.85, 27.0, 17.0, 13.0),
        "1-1/2": (48.78, 13, 40.9, 5.95, 5.10, 32.0, 21.0, 13.0),
        "2": (61.23, 16, 52.6, 6.50, 5.55, 38.0, 25.0, 19.0),
        "2-1/2": (74.0, 16, 62.7, 8.20, 7.00, 41.5, 29.0, 19.0),
        "3": (89.98, 16, 77.9, 8.90, 7.60, 57.5, 31.5, 19.0),
        "4": (115.63, 19, 102.25, 10.03, 8.55, 66.5, 41.5, 19.0),
    }.items()
}

THD3000: Dict[str, Dict[str, float]] = {
    # NPS: B (min thread length), H (band OD), G (min wall), A90, A45, W (coupling length), Wd (coupling OD)
    k: dict(zip(("B", "H", "G", "A90", "A45", "W", "Wd"), v))
    for k, v in {
        "1/2": (10.9, 38, 4.09, 33, 25, 48, 28),
        "3/4": (12.7, 46, 4.32, 38, 28, 51, 35),
        "1": (14.7, 56, 4.98, 44, 33, 60, 44),
        "1-1/4": (17.0, 62, 5.28, 51, 35, 67, 57),
        "1-1/2": (17.8, 75, 5.56, 60, 43, 79, 64),
        "2": (19.0, 84, 7.14, 64, 44, 86, 76),
        "2-1/2": (23.6, 102, 7.65, 83, 52, 92, 92),
        "3": (25.9, 121, 8.84, 95, 64, 108, 108),
        "4": (27.7, 152, 11.18, 114, 79, 121, 140),
    }.items()
}

UNION3000: Dict[str, Dict[str, float]] = {
    # NPS: L (laying length end to end), N (nut across flats)
    "1/2": {"L": 49.0, "N": 58.4},
    "3/4": {"L": 56.9, "N": 66.0},
    "1": {"L": 62.0, "N": 78.7},
    "1-1/4": {"L": 71.1, "N": 94.0},
    "1-1/2": {"L": 76.5, "N": 111.8},
    "2": {"L": 86.1, "N": 132.1},
    "2-1/2": {"L": 102.4, "N": 149.9},
    "3": {"L": 109.0, "N": 175.3},
}

# ASME B1.20.1: NPS -> (threads per inch, pipe OD D in, L1 hand-tight in)
_NPT = {
    "1/8": (27, 0.405, 0.180), "1/4": (18, 0.540, 0.200), "3/8": (18, 0.675, 0.240),
    "1/2": (14, 0.840, 0.320), "3/4": (14, 1.050, 0.339), "1": (11.5, 1.315, 0.400),
    "1-1/4": (11.5, 1.660, 0.420), "1-1/2": (11.5, 1.900, 0.420), "2": (11.5, 2.375, 0.436),
    "2-1/2": (8, 2.875, 0.682), "3": (8, 3.500, 0.766), "3-1/2": (8, 4.000, 0.821),
    "4": (8, 4.500, 0.844), "5": (8, 5.563, 0.937), "6": (8, 6.625, 0.958),
    "8": (8, 8.625, 1.063), "10": (8, 10.750, 1.210), "12": (8, 12.750, 1.360),
}  # fmt: skip

NPT_TAPER = 1.0 / 16.0  # on the diameter, per unit length


def npt(nps: str) -> Dict[str, float]:
    """B1.20.1 geometry in mm: ``p`` pitch, ``tpi``, ``D`` pipe OD, ``E0`` /
    ``E1`` pitch diameters at the pipe end / hand-tight plane, ``L1``, ``L2``,
    ``h`` thread height, and the major / minor diameters at the pipe end."""
    tpi, d, l1 = _NPT[nps]
    p = 1.0 / tpi
    e0 = d - (0.05 * d + 1.1) * p
    l2 = (0.80 * d + 6.8) * p
    e1 = e0 + NPT_TAPER * l1
    h = 0.8 * p
    return {
        "tpi": float(tpi),
        "p": p * IN,
        "D": d * IN,
        "E0": e0 * IN,
        "E1": e1 * IN,
        "L1": l1 * IN,
        "L2": l2 * IN,
        "h": h * IN,
        "major0": (e0 + h) * IN,
        "minor0": (e0 - h) * IN,
    }


NPT_SIZES = tuple(_NPT)
