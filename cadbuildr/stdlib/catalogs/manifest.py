"""The per-vendor catalog manifest (``cadbuildr.stdlib.catalogs-manifest/1``).

One section per vendor: identity, data policy, licensing file, vendor-CAD
policy, and every family with its library item, source pages, approximations
and SKU rows. CLI: ``python -m cadbuildr.stdlib.catalogs manifest [vendor]``.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from .core import families, vendor, vendors

VENDOR_MANIFEST_FORMAT = "cadbuildr.stdlib.catalogs-manifest/1"


def vendor_manifest(vendor_id: Optional[str] = None) -> Dict[str, Any]:
    """Every registered vendor (or one) with its families and SKUs."""
    selected = [vendor(vendor_id)] if vendor_id else vendors()
    out: Dict[str, Any] = {"format": VENDOR_MANIFEST_FORMAT, "vendors": {}}
    for v in selected:
        fams = families(v.id)
        out["vendors"][v.id] = {
            **v.to_json(),
            "families": {f.id: f.to_json() for f in fams},
            "sku_count": sum(len(f.skus) for f in fams),
        }
    return out
