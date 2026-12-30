"""Deep-groove ball bearings (the 6xx / 68xx metric series)."""

from typing import ClassVar

from cadbuildr.foundation import Part, Sketch, Point, Circle, Extrusion
from cadbuildr.foundation.interfaces import BearingFace, Bore
from cadbuildr.foundation.library import OneOf, part
from cadbuildr.stdlib.common import STEEL, BLACK_OXIDE, add_axial_anchors
from cadbuildr.stdlib.choices import pick


@part(
    category="Bearings/Ball Bearings",
    name="Deep Groove Ball Bearing",
    standard="ISO 15 · 6xx / 68xx series",
    description="Shielded deep-groove ball bearing modeled as inner + outer races with a recessed shield face.",
    catalog_id="deep-groove-ball-bearing",
    featured=True,
    example={"model": "608"},
)
class DeepGrooveBearing(Part):
    """Shielded deep-groove ball bearing modeled as inner + outer races with a
    recessed shield face.

    Example::

        from cadbuildr.stdlib.bearings import DeepGrooveBearing

        DeepGrooveBearing(model="608")

    Interfaces (default inputs, mm): ``bottom`` BearingFace at (0, 0, 0),
    facing -Z; ``top`` BearingFace at (0, 0, 7), facing +Z; ``axis`` Bore at
    (0, 0, 0), facing +Z.
    """

    # bore (d), outer diameter (D), width (B)
    TABLE: ClassVar[dict[str, dict[str, float]]] = {
        "623": {"d": 3.0, "D": 10.0, "B": 4.0},
        "MR85": {"d": 5.0, "D": 8.0, "B": 2.5},
        "624": {"d": 4.0, "D": 13.0, "B": 5.0},
        "625": {"d": 5.0, "D": 16.0, "B": 5.0},
        "626": {"d": 6.0, "D": 19.0, "B": 6.0},
        "688": {"d": 8.0, "D": 16.0, "B": 5.0},
        "608": {"d": 8.0, "D": 22.0, "B": 7.0},
        "6800": {"d": 10.0, "D": 19.0, "B": 5.0},
        "6801": {"d": 12.0, "D": 21.0, "B": 5.0},
        "6802": {"d": 15.0, "D": 24.0, "B": 5.0},
        "6803": {"d": 17.0, "D": 26.0, "B": 5.0},
        "6804": {"d": 20.0, "D": 32.0, "B": 7.0},
        "6805": {"d": 25.0, "D": 37.0, "B": 7.0},
    }
    # Catalogue mass (g) of the shielded bearing, ISO 15 thin-section 68xx
    # (SKF / INA tables): 6804 18 g (INA 6804-2RS).
    MASS_G: ClassVar[dict[str, float]] = {"6804": 18.0}
    # A US vendor per model (list price for one, 2026-12-09).
    VENDORS: ClassVar[dict[str, dict]] = {
        "6804": {
            "vendor": "VXB",
            "sku": "6804-2RS",
            "url": "https://vxb.com/products/6804-2rs-sealed-bearing-20x32x7",
            "unit_cost": 9.99,
            "currency": "USD",
        },
    }

    def __init__(self, model: OneOf[TABLE] = "608"):
        """Args:
        model: bearing designation (bore x outer diameter x width from ``TABLE``).
        """
        model = pick("model", model, self.TABLE)
        if model not in self.TABLE:
            raise ValueError(f"Unknown bearing '{model}'.")
        b = self.TABLE[model]
        outer_r, bore_r, width = b["D"] / 2, b["d"] / 2, b["B"]
        # Race band geometry: rings occupy the outer/inner thirds, shield recessed between.
        race = outer_r - bore_r
        outer_race_r = outer_r - race * 0.28
        inner_race_r = bore_r + race * 0.28
        shield_recess = min(0.6, width * 0.12)

        # Solid ring body.
        self.add_operation(
            Extrusion(Circle(Point(Sketch(self.xy()), 0, 0), outer_r), width)
        )
        self.add_operation(
            Extrusion(Circle(Point(Sketch(self.xy()), 0, 0), bore_r), width, cut=True)
        )

        # Recess the shield band on both faces by cutting the mid annulus, then
        # refilling the inner core so the bore stays open.
        for z0, z1 in ((0, shield_recess), (width - shield_recess, width)):
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), 0, 0), outer_race_r),
                    z0,
                    z1,
                    cut=True,
                )
            )
            self.add_operation(
                Extrusion(Circle(Point(Sketch(self.xy()), 0, 0), inner_race_r), z0, z1)
            )
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(self.xy()), 0, 0), bore_r), z0, z1, cut=True
                )
            )
        # Anchors: both ring faces + bore axis (``axis`` = the shaft line,
        # for a RevoluteJoint / CylindricalJoint onto a shaft).
        self.bore_radius, self.outer_radius, self.width = bore_r, outer_r, width
        add_axial_anchors(self, width)
        # Interfaces: either ring face on a BearingSeat, the bore on a Shaft.
        for face in ("bottom", "top"):
            self.add_interface(BearingFace(model=model, d=b["d"]), face)
        self.add_interface(Bore(d=b["d"]), "axis")
        self.paint(STEEL)
        self.shield_color = BLACK_OXIDE
        self.model = model

    def __bom__(self) -> dict:
        """Catalogue mass when :attr:`MASS_G` lists the model (the part
        number and designation come from the cadbuildr-bom stdlib producer)."""
        out: dict = {}
        mass = self.MASS_G.get(self.model)
        if mass is not None:
            out.update(mass_kg=mass / 1000.0, mass_source="catalog")
        vendor = self.VENDORS.get(self.model)
        if vendor is not None:
            out.update(vendors=[vendor], unit_cost=vendor["unit_cost"], currency="USD")
        return out
