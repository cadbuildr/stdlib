"""One library item for every vendor: a part by its part number.

``CatalogItem(part_number="1120-0005-0144")`` builds the family template the
number stands for (from a SKU table or a part-number grammar such as Misumi's
``PSFJ8-100`` or HIWIN's ``MGNR12R250``), and re-exposes every interface of
that part under the same name, so a parent assembly connects to it exactly as
it would to the part itself.
"""

from __future__ import annotations

from cadbuildr.foundation import Assembly
from cadbuildr.stdlib._library import catalogs_assembly as assembly

from .core import from_sku, lookup

__all__ = ["CatalogItem"]


@assembly(
    category="Any vendor",
    name="Part by number",
    configurations={
        "goBILDA U-channel": dict(part_number="1120-0005-0144"),
        "goBILDA Yellow Jacket": dict(part_number="5203-2402-0019"),
        "Misumi linear shaft": dict(part_number="PSFJ8-150"),
        "HIWIN MGN12 rail": dict(part_number="MGNR12R250"),
    },
)
class CatalogItem(Assembly):
    """Any catalog part by its vendor part number (``vendor:number`` if two
    vendors share it).

    Example::

        from cadbuildr.stdlib.catalogs import CatalogItem

        CatalogItem(part_number="1120-0005-0144")

    Interfaces (default inputs, mm): ``web_<n>`` GoBildaPatternThru (n = 0 to
    4), facing -Z; ``web_<n>_r90`` GoBildaPatternThru (n = 0 to 4), facing -Z;
    ``seat_web_<n>`` BearingSeat (n = 0 to 4), facing -Z; ``side_l_<n>``
    GoBildaPatternThru (n = 0 to 4), facing -Y; ``seat_side_l_<n>`` BearingSeat
    (n = 0 to 4), facing -Y; ``side_r_<n>`` GoBildaPatternThru (n = 0 to 4),
    facing +Y; ``seat_side_r_<n>`` BearingSeat (n = 0 to 4), facing +Y.

    Args:
        part_number: the vendor part number, e.g. 1120-0005-0144 (goBILDA),
            PSFJ8-150 (Misumi), MGN12H (HIWIN).
    """

    def __init__(self, part_number: str = "1120-0005-0144"):
        row = lookup(part_number)
        part = from_sku(row.key)
        self.ground(part)
        for node in list(getattr(part, "interfaces", None) or []):
            self.expose(node, node.anchor.name.value)
        self.part_number, self.vendor = row.sku, row.vendor
