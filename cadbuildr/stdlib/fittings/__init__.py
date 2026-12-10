"""Pipe and tube fittings: flanges (EN 1092-1 / ASME B16.5), BSP G port
bosses, G1/4 stop plugs and hose barbs. Every fluid connection carries a
:class:`~cadbuildr.stdlib.interfaces.Port` / ``PortEnd`` so
``assembly.connect`` seats a fitting in its port and refuses a mismatch."""

from .flange_part import Flange
from .ports import HoseBarb, PortPlug, ThreadedPortBoss

__all__ = ["Flange", "HoseBarb", "PortPlug", "ThreadedPortBoss"]
