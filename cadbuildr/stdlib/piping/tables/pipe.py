"""Pipe and tube dimension tables (outside diameter and wall, mm).

* Steel pipe, NPS 1/8 - 24: **ASME B36.10M-2018** Table 1 (welded and seamless
  wrought steel: schedules 10, 40, 80, 160, STD, XS, XXS) and **ASME
  B36.19M-2018** Table 1 (stainless: 5S, 10S, 40S, 80S). The S schedules equal
  the numbered ones except 10S at NPS 14-24 and 40S / 80S at NPS 12-24 (they
  stay at STD / XS walls). Cross-checked against the Texas Flange steel pipe
  chart (https://www.texasflange.com/steel-pipe/).
* Metric steel tube, DN 10 - 600: **EN 10220:2002** / **ISO 4200:1991**
  series-1 outside diameters with the EN 10220 preferred wall list; the
  wall range each OD is produced in is read from the EN 10220 mass table as
  republished at https://blog.projectmaterials.com/pipes/en-10220-pipe-specification.
* Copper water tube 1/4 - 6: **ASTM B88-22** Table 1 (OD = nominal + 1/8 in;
  types K, L, M). Values as in https://engineersedge.com/fluid_flow/copper_tubing_size_chart_astm_b88_13181.htm.
* PVC pipe, NPS 1/8 - 24: **ASTM D1785-15** Table 1 (schedules 40 and 80;
  OD as steel pipe; minimum walls equal the B36.10M schedule 40 / 80 walls,
  except NPS 12 sch 80 = 0.687 in).
"""

from __future__ import annotations

from typing import Dict, Tuple

from .sizes import IN

# --------------------------------------------------------------------------- #
# ASME B36.10M / B36.19M (mm). None = not listed for that size.
# columns: OD, 5S, 10S, 10, 40, 80, 160, XXS
# --------------------------------------------------------------------------- #
_B36 = {
    "1/8": (10.3, None, 1.24, 1.24, 1.73, 2.41, None, None),
    "1/4": (13.7, None, 1.65, 1.65, 2.24, 3.02, None, None),
    "3/8": (17.1, None, 1.65, 1.65, 2.31, 3.20, None, None),
    "1/2": (21.3, 1.65, 2.11, 2.11, 2.77, 3.73, 4.78, 7.47),
    "3/4": (26.7, 1.65, 2.11, 2.11, 2.87, 3.91, 5.56, 7.82),
    "1": (33.4, 1.65, 2.77, 2.77, 3.38, 4.55, 6.35, 9.09),
    "1-1/4": (42.2, 1.65, 2.77, 2.77, 3.56, 4.85, 6.35, 9.70),
    "1-1/2": (48.3, 1.65, 2.77, 2.77, 3.68, 5.08, 7.14, 10.15),
    "2": (60.3, 1.65, 2.77, 2.77, 3.91, 5.54, 8.74, 11.07),
    "2-1/2": (73.0, 2.11, 3.05, 3.05, 5.16, 7.01, 9.53, 14.02),
    "3": (88.9, 2.11, 3.05, 3.05, 5.49, 7.62, 11.13, 15.24),
    "3-1/2": (101.6, 2.11, 3.05, 3.05, 5.74, 8.08, None, None),
    "4": (114.3, 2.11, 3.05, 3.05, 6.02, 8.56, 13.49, 17.12),
    "5": (141.3, 2.77, 3.40, 3.40, 6.55, 9.53, 15.88, 19.05),
    "6": (168.3, 2.77, 3.40, 3.40, 7.11, 10.97, 18.26, 21.95),
    "8": (219.1, 2.77, 3.76, 3.76, 8.18, 12.70, 23.01, 22.23),
    "10": (273.0, 3.40, 4.19, 4.19, 9.27, 15.09, 28.58, 25.40),
    "12": (323.8, 3.96, 4.57, 4.57, 10.31, 17.48, 33.32, 25.40),
    "14": (355.6, 3.96, 4.78, 6.35, 11.13, 19.05, 35.71, None),
    "16": (406.4, 4.19, 4.78, 6.35, 12.70, 21.44, 40.49, None),
    "18": (457.0, 4.19, 4.78, 6.35, 14.27, 23.83, 45.24, None),
    "20": (508.0, 4.78, 5.54, 6.35, 15.09, 26.19, 50.01, None),
    "24": (610.0, 5.54, 6.35, 6.35, 17.48, 30.96, 59.54, None),
}

STD_ABOVE_10 = 9.53  # B36.10M: STD wall is 9.53 mm for NPS 12 and up
XS_ABOVE_8 = 12.70  # B36.10M: XS wall is 12.70 mm for NPS 10 and up

SCHEDULES = ("5S", "10S", "10", "40", "80", "160", "XXS", "STD", "XS", "40S", "80S")


def _steel_table() -> Dict[str, Dict[str, float]]:
    out: Dict[str, Dict[str, float]] = {}
    for nps, (od, s5, s10s, s10, s40, s80, s160, xxs) in _B36.items():
        big12 = nps in ("12", "14", "16", "18", "20", "24")
        big10 = big12 or nps == "10"
        row = {
            "OD": od,
            "5S": s5,
            "10S": s10s,
            "10": s10,
            "40": s40,
            "80": s80,
            "160": s160,
            "XXS": xxs,
            "STD": STD_ABOVE_10 if big12 else s40,
            "XS": XS_ABOVE_8 if big10 else s80,
            "40S": STD_ABOVE_10 if big12 else s40,
            "80S": XS_ABOVE_8 if big10 else s80,
        }
        out[nps] = {k: v for k, v in row.items() if v is not None}
    return out


STEEL_PIPE: Dict[str, Dict[str, float]] = _steel_table()

# --------------------------------------------------------------------------- #
# EN 10220 / ISO 4200 (mm): DN -> (series-1 OD, min wall, max wall, typical wall)
# typical = the wall most often stocked for EN 10216-2 / EN 10217 pressure
# pipe (Estimated: a stockist convention, not a value of EN 10220).
# --------------------------------------------------------------------------- #
EN_PIPE: Dict[int, Tuple[float, float, float, float]] = {
    10: (17.2, 0.5, 4.5, 1.8),
    15: (21.3, 0.5, 5.4, 2.0),
    20: (26.9, 0.5, 8.0, 2.3),
    25: (33.7, 0.5, 8.8, 2.6),
    32: (42.4, 0.5, 10.0, 2.6),
    40: (48.3, 0.6, 12.5, 2.6),
    50: (60.3, 0.6, 16.0, 2.9),
    65: (76.1, 0.8, 20.0, 2.9),
    80: (88.9, 0.8, 25.0, 3.2),
    100: (114.3, 1.2, 32.0, 3.6),
    125: (139.7, 1.6, 40.0, 4.0),
    150: (168.3, 1.6, 50.0, 4.5),
    200: (219.1, 1.8, 65.0, 6.3),
    250: (273.0, 2.0, 65.0, 6.3),
    300: (323.9, 2.6, 65.0, 7.1),
    350: (355.6, 2.6, 65.0, 8.0),
    400: (406.4, 2.6, 65.0, 8.8),
    450: (457.0, 3.2, 65.0, 10.0),
    500: (508.0, 3.2, 65.0, 11.0),
    600: (610.0, 3.2, 65.0, 12.5),
}

# EN 10220 Table 1 preferred wall thicknesses (mm).
EN_WALLS: Tuple[float, ...] = (
    0.5, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.3, 2.6, 2.9, 3.2, 3.6, 4.0,
    4.5, 5.0, 5.4, 5.6, 6.3, 7.1, 8.0, 8.8, 10.0, 11.0, 12.5, 14.2, 16.0, 17.5,
    20.0, 22.2, 25.0, 28.0, 30.0, 32.0, 36.0, 40.0, 45.0, 50.0, 55.0, 60.0, 65.0,
)  # fmt: skip

# --------------------------------------------------------------------------- #
# ASTM B88 copper water tube (inches): size -> (OD, K, L, M)
# --------------------------------------------------------------------------- #
_B88_IN = {
    "1/4": (0.375, 0.035, 0.030, None),
    "3/8": (0.500, 0.049, 0.035, 0.025),
    "1/2": (0.625, 0.049, 0.040, 0.028),
    "5/8": (0.750, 0.049, 0.042, None),
    "3/4": (0.875, 0.065, 0.045, 0.032),
    "1": (1.125, 0.065, 0.050, 0.035),
    "1-1/4": (1.375, 0.065, 0.055, 0.042),
    "1-1/2": (1.625, 0.072, 0.060, 0.049),
    "2": (2.125, 0.083, 0.070, 0.058),
    "2-1/2": (2.625, 0.095, 0.080, 0.065),
    "3": (3.125, 0.109, 0.090, 0.072),
    "3-1/2": (3.625, 0.120, 0.100, 0.083),
    "4": (4.125, 0.134, 0.110, 0.095),
    "5": (5.125, 0.160, 0.125, 0.109),
    "6": (6.125, 0.192, 0.140, 0.122),
}

COPPER_TUBE: Dict[str, Dict[str, float]] = {
    size: {
        k: round(v * IN, 3) for k, v in zip(("OD", "K", "L", "M"), row) if v is not None
    }
    for size, row in _B88_IN.items()
}

# --------------------------------------------------------------------------- #
# ASTM D1785 PVC (mm): schedule 40 / 80 minimum walls.
# --------------------------------------------------------------------------- #
PVC_PIPE: Dict[str, Dict[str, float]] = {
    nps: {
        "OD": row["OD"],
        "40": row["40"],
        "80": round(0.687 * IN, 2) if nps == "12" else row["80"],
    }
    for nps, row in STEEL_PIPE.items()
}

# Densities (kg/m3) used by the BOM mass.
DENSITY = {
    "carbon steel": 7850.0,  # EN 10220 mass formula uses 7.85 kg/dm3
    "stainless steel": 7930.0,  # ASME B36.19M mass basis (Estimated: 304/316 typical)
    "copper": 8940.0,  # ASTM B88 mass basis (C12200)
    "PVC": 1400.0,  # Estimated: PVC 12454 typical, ASTM D1784
}
