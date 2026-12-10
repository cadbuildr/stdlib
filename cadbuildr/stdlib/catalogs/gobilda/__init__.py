"""goBILDA catalog: the 8 mm grid / 14 mm bore pattern system.

Families: U-channels (1120 / 1121 / 1143), grid plates (1116 / 1117 / 1127),
square beams (1106), Sonic Hubs (1309), NEMA face-tapped stepper mounts
(1700), Yellow Jacket motors (5203), 8 mm REX shafts (2106), flanged
bearings (1611), plus the ``GoBildaMotorFrame`` and ``GoBildaDriveModule``
assemblies. Data policy: ``LICENSING.md`` here.
"""

from . import pattern  # noqa: F401  (registers the goBILDA mate rules)
from .parts import GoBildaChannel, GoBildaGridPlate, GoBildaNemaMount, GoBildaSonicHub
from .motion import (
    GoBildaFlangedBearing,
    GoBildaRexShaft,
    GoBildaSquareBeam,
    GoBildaYellowJacket,
)
from .assemblies import GoBildaDriveModule, GoBildaMotorFrame
from .pattern import GoBildaPatternTapped, GoBildaPatternThru

__all__ = [
    "GoBildaChannel",
    "GoBildaDriveModule",
    "GoBildaFlangedBearing",
    "GoBildaGridPlate",
    "GoBildaMotorFrame",
    "GoBildaNemaMount",
    "GoBildaPatternTapped",
    "GoBildaPatternThru",
    "GoBildaRexShaft",
    "GoBildaSonicHub",
    "GoBildaSquareBeam",
    "GoBildaYellowJacket",
]
