"""Third-party vendor catalogs as data: family templates + SKU tables.

One parametric ``@part`` per product family (interfaces + anchors), SKU tables
mapping vendor part numbers to family parameters (product URL, source pages,
what is approximated), BOM data through the cadbuildr-bom contract
(``__bom__``), and optional vendor STEP from the user's own cache.

    from cadbuildr.stdlib.catalogs import from_sku, lookup, vendor_manifest
    channel = from_sku("1120-0005-0144")        # goBILDA U-channel, 5 hole
    lookup("1309-0016-4008").url                 # its product page
    vendor_manifest()["vendors"]["gobilda"]      # families, SKUs, sources, policy
    select("peak_torque_nm>=40", "mass_kg<=1.5")  # spec query, every vendor

Vendors outside stdlib ship as their own package (one per vendor, e.g.
``cadbuildr-vendor-myactuator``) and register through the ``cadbuildr.catalogs``
entry point; installed, they show up in lookup / select / the manifest.

Data stance (every vendor): dimensions come from published pages and
drawings, or are measured from the vendor's STEP files; the source is cited
per family and every unverified value is listed as estimated. Vendor STEP
files are never committed or redistributed: they live only on the user's
machine (scratch measurements, or the user cache). No copyrighted text,
images or prices are stored. Per-vendor rules: ``<vendor>/LICENSING.md``.
"""

from .core import (
    BUSES,
    CABINET_KINDS,
    ENTRY_POINT_GROUP,
    EXTENSIONS,
    FIXINGS,
    GEAR_TYPES,
    OVERLAYS,
    SPEC_FIELDS,
    AmbiguousSku,
    CatalogError,
    Family,
    SkuRow,
    SpecField,
    UnknownSku,
    Vendor,
    bom_for,
    families,
    family,
    from_sku,
    load_vendor_packages,
    lookup,
    register_family,
    register_vendor,
    select,
    sku_table,
    vendor,
    vendors,
)
from .step_cache import (
    StepNotCached,
    StepPolicyError,
    cache_dir,
    cached_step_path,
    download_step,
    store_step,
    vendor_step,
)
from .manifest import VENDOR_MANIFEST_FORMAT, vendor_manifest
from . import gobilda  # noqa: F401  (registers the goBILDA vendor + families)
from . import hiwin, misumi  # noqa: F401  (registers HIWIN + Misumi grammars)
from .generic import CatalogItem
from .gobilda import (
    GoBildaChannel,
    GoBildaDriveModule,
    GoBildaFlangedBearing,
    GoBildaGridPlate,
    GoBildaMotorFrame,
    GoBildaNemaMount,
    GoBildaRexShaft,
    GoBildaSonicHub,
    GoBildaSquareBeam,
    GoBildaYellowJacket,
)
from .hiwin import HiwinLinearGuide, HiwinMgnBlock, HiwinMgnRail
from .misumi import MisumiLinearShaft

LIBRARY_ID = "stdlib.catalogs"
LIBRARY_NAME = "Vendor catalogs"
LIBRARY_TAB = "Catalogs"
TOOLBAR = {
    "tab": LIBRARY_TAB,
    "sections": [
        {
            "id": "gobilda-structure",
            "label": "goBILDA structure",
            "items": ["GoBildaChannel", "GoBildaGridPlate", "GoBildaSquareBeam"],
        },
        {
            "id": "gobilda-motion",
            "label": "goBILDA motion",
            "items": [
                "GoBildaYellowJacket",
                "GoBildaNemaMount",
                "GoBildaSonicHub",
                "GoBildaRexShaft",
                "GoBildaFlangedBearing",
            ],
        },
        {
            "id": "gobilda-assemblies",
            "label": "goBILDA assemblies",
            "items": ["GoBildaMotorFrame", "GoBildaDriveModule"],
        },
        {
            "id": "linear-guides",
            "label": "Linear motion (HIWIN, Misumi)",
            "items": [
                "HiwinMgnRail",
                "HiwinMgnBlock",
                "HiwinLinearGuide",
                "MisumiLinearShaft",
            ],
        },
        {"id": "any-vendor", "label": "Any vendor", "items": ["CatalogItem"]},
    ],
}

__all__ = [
    "AmbiguousSku",
    "CatalogError",
    "ENTRY_POINT_GROUP",
    "BUSES",
    "GEAR_TYPES",
    "SPEC_FIELDS",
    "CABINET_KINDS",
    "EXTENSIONS",
    "FIXINGS",
    "OVERLAYS",
    "SpecField",
    "load_vendor_packages",
    "select",
    "CatalogItem",
    "GoBildaDriveModule",
    "GoBildaFlangedBearing",
    "GoBildaRexShaft",
    "GoBildaSquareBeam",
    "GoBildaYellowJacket",
    "HiwinLinearGuide",
    "HiwinMgnBlock",
    "HiwinMgnRail",
    "MisumiLinearShaft",
    "Family",
    "GoBildaChannel",
    "GoBildaGridPlate",
    "GoBildaMotorFrame",
    "GoBildaNemaMount",
    "GoBildaSonicHub",
    "SkuRow",
    "StepNotCached",
    "StepPolicyError",
    "UnknownSku",
    "VENDOR_MANIFEST_FORMAT",
    "Vendor",
    "bom_for",
    "cache_dir",
    "cached_step_path",
    "download_step",
    "families",
    "family",
    "from_sku",
    "lookup",
    "register_family",
    "register_vendor",
    "sku_table",
    "store_step",
    "vendor",
    "vendor_manifest",
    "vendor_step",
    "vendors",
]
