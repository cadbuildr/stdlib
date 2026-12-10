"""HIWIN catalog: MGN miniature linear guideways (rails, blocks, sets).

Model codes are parsed from HIWIN's published ordering grammar:
``MGN12H`` (a block), ``MGNR12R250`` (a 250 mm rail), ``MGN12H2R400`` (a set:
two blocks on a 400 mm rail). Dimensions come from the published MG series
dimension table. Data policy: ``LICENSING.md`` here.
"""

from .mgn import (
    MGN,
    HiwinLinearGuide,
    HiwinMgnBlock,
    HiwinMgnRail,
    HiwinBlockSeat,
    HiwinRailTrack,
    parse_mgn,
)

__all__ = [
    "MGN",
    "HiwinBlockSeat",
    "HiwinLinearGuide",
    "HiwinMgnBlock",
    "HiwinMgnRail",
    "HiwinRailTrack",
    "parse_mgn",
]
