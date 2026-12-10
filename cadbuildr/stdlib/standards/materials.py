"""Engineering materials: density, stiffness, strength, indicative cost, process flags.

::

    m = material("6061-T6")          # Material(density=2700 kg/m³, E=68.9 GPa, ...)
    m.mass_kg(125_000)               # 0.3375 kg for 125 cm³
    m.cost(125_000)                  # 1.52 (USD, indicative)
    material("stainless steel A2")   # keyword match -> stainless_304
    materials_for("fdm")             # [PLA, PETG, ABS, ASA, ...]

Density, stiffness and strength come from the materials library
(:mod:`cadbuildr.foundation.materials`); this table adds cost, processes and
machinability. Values are nominal room-temperature handbook figures (MatWeb /
supplier datasheets / ASM; EN 10025 / EN 10088 / EN 573 / EN 485 grades), to
size and estimate, not to certify: yield is the 0.2 % proof stress in the stated
temper (``None`` for brittle or elastomeric materials), printed-polymer
values are for typical FDM parts along the layers. ``cost_per_kg`` is an
indicative small-quantity USD price (2025 stock / filament), only for
early cost roll-ups; override it with your supplier's price.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, FrozenSet, List, Optional

from cadbuildr.foundation.materials import MATERIAL_LIBRARY, find_material

from ._common import UnknownSize

__all__ = [
    "MATERIALS",
    "Material",
    "material",
    "materials_for",
]

PROCESSES = ("cnc", "sheet", "weld", "cast", "laser", "fdm", "sla", "sls", "wood")


@dataclass(frozen=True)
class Material:
    """One material. Units: density kg/m³, ``E`` GPa, ``yield_mpa`` / ``uts_mpa`` MPa."""

    key: str
    name: str
    family: str  # steel / stainless / aluminium / copper / titanium / iron / polymer / composite / wood / elastomer
    density: float
    E: float
    yield_mpa: Optional[float]
    uts_mpa: Optional[float]
    cost_per_kg: float
    processes: FrozenSet[str] = field(default_factory=frozenset)
    machinability: str = "n/a"  # excellent / good / fair / poor / n/a
    keywords: tuple = ()
    sheet_metal: Optional[str] = None  # foundation.sheet_metal_materials key
    color: Optional[str] = None  # a render colour (hex)

    @property
    def printable(self) -> bool:
        """True for FDM / SLA / SLS materials."""
        return bool(self.processes & {"fdm", "sla", "sls"})

    @property
    def machinable(self) -> bool:
        return "cnc" in self.processes

    @property
    def specific_stiffness(self) -> float:
        """E / density, MN·m/kg (higher = stiffer for the weight)."""
        return round(self.E * 1e3 / self.density, 3)

    def mass_kg(self, volume_mm3: float) -> float:
        """Mass of ``volume_mm3`` mm³ in kg."""
        return float(volume_mm3) * 1e-9 * self.density

    def cost(self, volume_mm3: float) -> float:
        """Indicative raw-material cost (USD) of ``volume_mm3`` mm³ (no scrap / machining)."""
        return round(self.mass_kg(volume_mm3) * self.cost_per_kg, 4)


def _m(
    key,
    family,
    cost,
    processes,
    mach="n/a",
    sheet=None,
    color=None,
):
    p = MATERIAL_LIBRARY[key]  # density, stiffness and strength: one record
    return Material(
        key=key,
        name=p.name,
        family=family,
        density=p.density,
        E=p.young_modulus / 1e9,
        yield_mpa=p.yield_strength and p.yield_strength / 1e6,
        uts_mpa=p.ultimate_strength and p.ultimate_strength / 1e6,
        cost_per_kg=float(cost),
        processes=frozenset(processes),
        machinability=mach,
        keywords=p.keywords,
        sheet_metal=sheet,
        color=color,
    )


# fmt: off
_ALL: List[Material] = [
    # Steels
    _m("s235", "steel", 1.2,
       {"cnc", "sheet", "weld", "laser"}, "good",
       "hot_rolled_steel", "#7d8288"),
    _m("dc01", "steel", 1.4,
       {"sheet", "weld", "laser"}, "good", "cold_rolled_steel", "#8a9096"),
    _m("c45", "steel", 1.8,
       {"cnc", "weld"}, "good", None, "#8e949a"),
    _m("42crmo4", "steel", 3.0,
       {"cnc"}, "fair", None, "#6f757b"),
    _m("11smnpb30", "steel", 1.8,
       {"cnc"}, "excellent", None, "#9ea4ab"),
    _m("stainless_304", "stainless", 4.0,
       {"cnc", "sheet", "weld", "laser"}, "fair",
       "stainless_304", "#b7bcc2"),
    _m("stainless_316", "stainless", 5.0,
       {"cnc", "sheet", "weld", "laser"}, "fair",
       "stainless_316", "#b9bec4"),
    _m("spring_steel", "steel", 3.5,
       set(), "n/a", None, "#5f6368"),
    _m("stainless_301", "stainless", 9.0,
       set(), "n/a", None, "#b3b8be"),
    _m("almg3", "aluminium", 5.0,
       {"sheet"}, "good", None, "#c9ced3"),
    _m("gjl250", "iron", 2.0,
       {"cast", "cnc"}, "good", None, "#55595e"),
    # Aluminium
    _m("6061_t6", "aluminium", 4.5,
       {"cnc", "sheet", "weld"}, "good", "aluminum_6061_t6", "#c7ccd1"),
    _m("6082_t6", "aluminium", 4.0,
       {"cnc", "weld"}, "good", None, "#c5cacf"),
    _m("6063_t5", "aluminium", 4.0,
       {"cnc"}, "fair", None, "#cfd3d7"),
    _m("7075_t6", "aluminium", 9.0,
       {"cnc"}, "good", None, "#bcc1c6"),
    _m("5052_h32", "aluminium", 5.0,
       {"sheet", "weld", "laser"}, "fair", "aluminum_5052_h32", "#cdd2d6"),
    # Copper alloys, titanium
    _m("brass_cw614n", "copper", 9.0,
       {"cnc"}, "excellent", "brass_260", "#b5a642"),
    _m("copper_c110", "copper", 11.0,
       {"cnc", "sheet"}, "poor", "copper_c110", "#b87333"),
    _m("bronze_cusn8", "copper", 14.0,
       {"cnc"}, "good", None, "#a97142"),
    _m("ti6al4v", "titanium", 40.0,
       {"cnc"}, "poor", None, "#8b8f94"),
    # Engineering plastics (machined / moulded)
    _m("pom", "polymer", 7.0,
       {"cnc"}, "excellent", None, "#f2f0ea"),
    _m("pa6", "polymer", 7.0,
       {"cnc"}, "good", None, "#e8e4d8"),
    _m("pc", "polymer", 6.0,
       {"cnc", "laser"}, "good", None, "#dfe8ee"),
    _m("pmma", "polymer", 5.0,
       {"laser", "cnc"}, "fair", None, "#d6eef5"),
    _m("ptfe", "polymer", 25.0,
       {"cnc"}, "good", None, "#f7f7f5"),
    _m("uhmwpe", "polymer", 8.0,
       {"cnc"}, "good", None, "#f4f4f0"),
    # 3D-printing polymers (typical FDM part properties)
    _m("pla", "polymer", 20.0,
       {"fdm"}, "n/a", None, "#e0e0e0"),
    _m("petg", "polymer", 22.0,
       {"fdm"}, "n/a", None, "#cfe3e8"),
    _m("abs", "polymer", 22.0,
       {"fdm"}, "n/a", None, "#f0efe9"),
    _m("asa", "polymer", 28.0,
       {"fdm"}, "n/a", None, "#ecebe5"),
    _m("pa_cf", "polymer", 70.0,
       {"fdm"}, "n/a", None, "#2b2d30"),
    _m("tpu_95a", "elastomer", 35.0,
       {"fdm"}, "n/a", None, "#3a3d42"),
    _m("pa12_sls", "polymer", 90.0,
       {"sls"}, "n/a", None, "#9a9a9a"),
    _m("resin_std", "polymer", 60.0,
       {"sla"}, "n/a", None, "#8f9ba3"),
    # Composites, wood, elastomers
    _m("cfrp_plate", "composite", 120.0,
       {"cnc", "laser"}, "fair", None, "#1f2124"),
    _m("g10", "composite", 25.0,
       {"cnc"}, "fair", None, "#d8d39a"),
    _m("plywood_birch", "wood", 2.5,
       {"cnc", "laser", "wood"}, "good", None, "#d9b98c"),
    _m("mdf", "wood", 1.0,
       {"cnc", "laser", "wood"}, "good", None, "#b99a73"),
    _m("pine", "wood", 1.5,
       {"wood"}, "good", None, "#e3c48f"),
    _m("oak", "wood", 6.0,
       {"wood", "cnc"}, "good", None, "#b08a5a"),
    _m("nbr_70", "elastomer", 15.0,
       set(), "n/a", None, "#202124"),
]

# fmt: on
MATERIALS: Dict[str, Material] = {m.key: m for m in _ALL}


def material(name: str) -> Material:
    """A material by key (``"6061_t6"``), name, or keyword (``"stainless steel A2"``,
    ``"Aluminium 6082"``). Longest matching keyword wins."""
    if isinstance(name, Material):
        return name
    best = find_material(name, among=MATERIALS)
    if best is None:
        raise UnknownSize(
            f"Unknown material {name!r}. Known keys: {', '.join(MATERIALS)}"
        )
    return MATERIALS[best.key]


def materials_for(process: str) -> List[Material]:
    """Materials usable with ``process`` (cnc / sheet / weld / cast / laser / fdm / sla / sls / wood)."""
    if process not in PROCESSES:
        raise UnknownSize(f"Unknown process {process!r}; one of {', '.join(PROCESSES)}")
    return [m for m in _ALL if process in m.processes]
