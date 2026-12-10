"""The per-vendor catalog manifest (``cadbuildr.stdlib.catalogs-manifest/1``).

One section per vendor: identity, data policy, licensing file, vendor-CAD
policy, catalog package + version, and every family with its library item,
source pages, approximations, ``last_verified`` date and SKU rows (with
typed specs and datasheet links). Vendor packages installed through the
``cadbuildr.catalogs`` entry point are included; one that fails to import is
listed under ``package_errors``. CLI: ``python -m cadbuildr.stdlib.catalogs manifest [vendor]``.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from .core import families, load_vendor_packages, vendor, vendors

VENDOR_MANIFEST_FORMAT = "cadbuildr.stdlib.catalogs-manifest/1"


def vendor_manifest(vendor_id: Optional[str] = None) -> Dict[str, Any]:
    """Every registered vendor (or one) with its families and SKUs."""
    selected = [vendor(vendor_id)] if vendor_id else vendors()
    out: Dict[str, Any] = {"format": VENDOR_MANIFEST_FORMAT, "vendors": {}}
    errors = load_vendor_packages()
    if errors:
        out["package_errors"] = errors
    for v in selected:
        fams = families(v.id)
        out["vendors"][v.id] = {
            **v.to_json(),
            "families": {f.id: f.to_json() for f in fams},
            "sku_count": sum(len(f.skus) for f in fams),
        }
    return out
