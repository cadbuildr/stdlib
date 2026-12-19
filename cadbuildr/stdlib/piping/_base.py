"""Shared part behaviour: pipe ends (anchor + ``PipeEnd``), the closed-form
volume every part keeps, mass and the ``__bom__`` record."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from cadbuildr.foundation import Part

from . import _geom as g
from .interfaces import PipeEnd

COLORS = {
    "carbon steel": "#5d6166",
    "stainless steel": "#b7bcc2",
    "copper": "#b87333",
    "PVC": "#d9dde0",
    "gasket": "#3d4a5c",
    "bolting": "#2b2d30",
    "envelope": "#e0a030",
}


class PipingPart(Part):
    """Mixin-style base: call :meth:`_setup` first in ``__init__``."""

    def _setup(self, *, standard: str, material: str, estimated: Sequence[str] = ()):
        self.standard = standard
        self.material_name = material
        self.estimated: List[str] = list(estimated)
        self.ends: Dict[
            str, Tuple[Tuple[float, ...], Tuple[float, ...], Tuple[float, ...]]
        ] = {}
        self.solid_volume = 0.0

    # -- ends ------------------------------------------------------------- #
    def _end(
        self,
        name: str,
        at: Sequence[float],
        z_axis: Sequence[float],
        x_axis: Optional[Sequence[float]] = None,
        **params: Any,
    ):
        """Anchor ``name`` at ``at`` (+Z = ``z_axis`` out of the end) with a
        ``PipeEnd`` interface carrying ``params``."""
        z = g.unit(z_axis)
        x = g.unit(x_axis) if x_axis is not None else g.any_perpendicular(z)
        g.anchor(self, name, at, z, x)
        self.ends[name] = (tuple(float(v) for v in at), z, x)
        self.add_interface(PipeEnd(**params), name)
        return self.interface(name)

    def end_spec(self, name: str) -> PipeEnd:
        """The ``PipeEnd`` value bound to end ``name``."""
        return self.interface(name).spec

    # -- quantities ------------------------------------------------------- #
    def volume_mm3(self) -> float:
        """Closed-form solid volume (mm3) of the modelled geometry."""
        return float(self.solid_volume)

    def mass_kg(self) -> float:
        from .tables.pipe import DENSITY

        density = DENSITY.get(self.material_name, DENSITY["carbon steel"])
        return self.volume_mm3() * 1e-9 * density

    def __bom__(self) -> Dict[str, Any]:
        record = {
            "designation": self.describe(),
            "description": self.describe(),
            "standard": self.standard,
            "material": self.material_name,
            "quantity": 1,
            "mass_kg": round(self.mass_kg(), 3),
            "mass_source": "computed",
            "extra": {"kind": type(self).__name__},
        }
        if self.estimated:
            record["notes"] = "; ".join(self.estimated)
        return record

    def describe(self) -> str:
        return type(self).__name__
