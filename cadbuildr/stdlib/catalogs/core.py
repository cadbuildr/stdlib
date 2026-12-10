"""Catalog framework: vendors, families, SKU tables and BOM data.

A **vendor catalog** is data, not geometry. Each vendor module declares:

* a :class:`Vendor` (name, homepage, data policy, the ``LICENSING.md`` that
  says what may be stored about it);
* one :class:`Family` per product family — the parametric ``@part`` that
  models every SKU of the family, the public page each dimension was read
  from (``sources``) and what had to be approximated (``approximated``);
* a SKU table per family: ``{vendor part number: SkuRow}``, each row the
  family parameters of that SKU plus its product URL.

Geometry is a pure function of the family parameters, so the framework
scales the way ``cadbuildr.electronics.catalog.digikey`` does: thousands of
part numbers collapse onto a handful of templates. Vendor data that is not a
dimension (prices, stock, descriptions, images, CAD files) is **never**
stored here; see each vendor's ``LICENSING.md``.

Lookup is global: :func:`lookup` (``"1120-0005-0144"`` -> row) and
:func:`from_sku` (-> a built part). A part number may be prefixed with its
vendor (``"gobilda:1120-0005-0144"``) when two vendors share a number.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Tuple

__all__ = [
    "AmbiguousSku",
    "CatalogError",
    "Family",
    "SkuRow",
    "UnknownSku",
    "Vendor",
    "bom_for",
    "families",
    "family",
    "from_sku",
    "lookup",
    "register_family",
    "register_vendor",
    "sku_table",
    "vendor",
    "vendors",
]


class CatalogError(ValueError):
    """Base class of every error cadbuildr-catalogs raises on purpose."""


class UnknownSku(CatalogError, KeyError):
    """No registered vendor catalog lists this part number."""

    def __str__(self) -> str:  # KeyError would repr() the message
        return str(self.args[0]) if self.args else "unknown SKU"


class AmbiguousSku(CatalogError):
    """Several vendors list the same part number: prefix it with the vendor."""


@dataclass(frozen=True)
class Vendor:
    """A vendor whose public catalog we model.

    ``data_policy`` is the one-line rule for this vendor (what we store,
    what we never store); ``licensing`` is the package-relative path of the
    vendor's full ``LICENSING.md``. ``step`` says how vendor CAD may be used:
    ``"user-download"`` (the user fetches it into their own cache, never
    redistributed), ``"none"`` (no vendor CAD at all).
    """

    id: str
    name: str
    homepage: str
    data_policy: str
    licensing: str
    step: str = "user-download"
    notes: str = ""

    def to_json(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "homepage": self.homepage,
            "data_policy": self.data_policy,
            "licensing": self.licensing,
            "step": self.step,
            "notes": self.notes,
        }


@dataclass(frozen=True)
class SkuRow:
    """One vendor part number: the family parameters that build it.

    ``params`` are the family template's inputs for this SKU (lengths in mm).
    ``url`` is the public product (or product-family) page; ``title`` is our
    own short designation (never the vendor's marketing copy).
    ``mass_g`` is set only when the vendor publishes it for that exact SKU.
    """

    vendor: str
    family: str
    sku: str
    title: str
    params: Mapping[str, Any]
    url: str
    mass_g: Optional[float] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "params", MappingProxyType(dict(self.params)))

    @property
    def key(self) -> str:
        return f"{self.vendor}:{self.sku}"

    def to_json(self) -> Dict[str, Any]:
        out = {
            "vendor": self.vendor,
            "family": self.family,
            "sku": self.sku,
            "title": self.title,
            "params": dict(self.params),
            "url": self.url,
        }
        if self.mass_g is not None:
            out["mass_g"] = self.mass_g
        return out


@dataclass
class Family:
    """A product family: one parametric template for many SKUs.

    ``item`` is the template's library item id (``"stdlib.catalogs:GoBildaChannel"``);
    ``build`` turns a row into a part (default: ``cls(sku=row.sku)``).
    ``parse`` is for vendors whose part numbers are a grammar, not a list
    (Misumi ``PSFJ8-100``, HIWIN ``MGNR12R250``): it returns the row of a
    part number it understands (``None`` otherwise) and :func:`lookup` tries
    it when no table lists the number. ``grammar`` documents it.
    ``sources`` lists the public pages every number came from;
    ``approximated`` names each value the vendor does not publish and how we
    chose it (shown in the vendor manifest so users know what to verify).
    """

    vendor: str
    id: str
    name: str
    cls: Any
    sources: Tuple[str, ...]
    approximated: Mapping[str, str] = field(default_factory=dict)
    material: Optional[str] = None
    finish: Optional[str] = None
    category: str = ""
    skus: Dict[str, SkuRow] = field(default_factory=dict)
    build: Optional[Callable[[SkuRow], Any]] = None
    parse: Optional[Callable[[str], Optional[SkuRow]]] = None
    grammar: Optional[str] = None
    examples: Tuple[str, ...] = ()

    @property
    def item(self) -> str:
        return f"catalogs:{self.cls.__name__}"

    def add(self, rows: Iterable[SkuRow]) -> "Family":
        for row in rows:
            if row.family != self.id or row.vendor != self.vendor:
                raise CatalogError(
                    f"SKU {row.sku}: row says {row.vendor}/{row.family}, "
                    f"added to {self.vendor}/{self.id}"
                )
            if row.sku in self.skus:
                raise CatalogError(f"{self.vendor}: SKU {row.sku} listed twice")
            self.skus[row.sku] = row
        return self

    def to_json(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "item": self.item,
            "category": self.category,
            "sources": list(self.sources),
            "approximated": dict(self.approximated),
            "material": self.material,
            "finish": self.finish,
            "skus": [r.to_json() for r in self.skus.values()],
            "grammar": self.grammar,
            "examples": list(self.examples),
        }


_VENDORS: Dict[str, Vendor] = {}
_FAMILIES: Dict[Tuple[str, str], Family] = {}


def register_vendor(v: Vendor) -> Vendor:
    if v.id in _VENDORS and _VENDORS[v.id] != v:
        raise CatalogError(f"vendor {v.id!r} registered twice with different data")
    _VENDORS[v.id] = v
    return v


def register_family(f: Family) -> Family:
    if f.vendor not in _VENDORS:
        raise CatalogError(f"family {f.id}: register vendor {f.vendor!r} first")
    _FAMILIES[(f.vendor, f.id)] = f
    return f


def vendors() -> List[Vendor]:
    return list(_VENDORS.values())


def vendor(vendor_id: str) -> Vendor:
    try:
        return _VENDORS[vendor_id]
    except KeyError:
        raise CatalogError(
            f"unknown vendor {vendor_id!r}; known: {sorted(_VENDORS)}"
        ) from None


def families(vendor_id: Optional[str] = None) -> List[Family]:
    return [f for (v, _), f in _FAMILIES.items() if vendor_id in (None, v)]


def family(vendor_id: str, family_id: str) -> Family:
    try:
        return _FAMILIES[(vendor_id, family_id)]
    except KeyError:
        known = sorted(fid for (v, fid) in _FAMILIES if v == vendor_id)
        raise CatalogError(
            f"{vendor_id}: unknown family {family_id!r}; known: {known}"
        ) from None


def sku_table(vendor_id: str, family_id: str) -> Dict[str, Dict[str, Any]]:
    """``{sku: params}`` of one family: what a template's ``OneOf[...]`` takes."""
    return {s: dict(r.params) for s, r in family(vendor_id, family_id).skus.items()}


def lookup(sku: str) -> SkuRow:
    """The row of a vendor part number (``"1120-0005-0144"`` or
    ``"gobilda:1120-0005-0144"``). Raises :class:`UnknownSku` /
    :class:`AmbiguousSku`."""
    text = str(sku).strip()
    wanted_vendor = None
    if ":" in text:
        wanted_vendor, text = text.split(":", 1)
        vendor(wanted_vendor)  # unknown vendor -> CatalogError
    hits = [
        f.skus[text]
        for (v, _), f in _FAMILIES.items()
        if text in f.skus and wanted_vendor in (None, v)
    ]
    if not hits:
        for (v, _), f in _FAMILIES.items():
            if f.parse is not None and wanted_vendor in (None, v):
                row = f.parse(text)
                if row is not None:
                    hits.append(row)
    if not hits:
        raise UnknownSku(
            f"no catalog lists part number {sku!r}"
            + (f" (vendor {wanted_vendor})" if wanted_vendor else "")
            + f"; vendors: {sorted(_VENDORS)}. List them with "
            "cadbuildr.stdlib.catalogs.vendor_manifest()"
        )
    if len(hits) > 1:
        raise AmbiguousSku(
            f"part number {sku!r} is listed by {sorted(h.vendor for h in hits)}: "
            f"write it '<vendor>:{text}'"
        )
    return hits[0]


def from_sku(sku: str, **overrides: Any) -> Any:
    """Build the part a vendor part number stands for: its family template
    with the SKU's parameters (``overrides`` go to the template too)."""
    row = lookup(sku)
    fam = family(row.vendor, row.family)
    if fam.build is not None:
        if overrides:
            raise CatalogError(
                f"{row.key}: {fam.name} is built from its part number alone; "
                f"overrides {sorted(overrides)} are not supported"
            )
        return fam.build(row)
    return fam.cls(sku=row.sku, **overrides)


# --------------------------------------------------------------------------- #
# BOM (the cadbuildr-bom ``BomInfo`` contract, as a plain mapping)
# --------------------------------------------------------------------------- #


def bom_for(row: SkuRow) -> Dict[str, Any]:
    """The BOM data of one SKU, as a mapping ``cadbuildr.bom.as_bom_info``
    accepts (``part_number``, ``designation``, ``vendors``...).

    Returned as a dict so this library does not depend on ``cadbuildr-bom``:
    family parts return it from ``__bom__()``, which the BOM builder calls.
    No price is set: prices are vendor data we do not store.
    """
    v = vendor(row.vendor)
    fam = family(row.vendor, row.family)
    out: Dict[str, Any] = {
        "part_number": row.sku,
        "designation": f"{v.name} {row.title}",
        "category": fam.category or None,
        "procurement": "buy",
        "material": fam.material,
        "finish": fam.finish,
        "vendors": [{"vendor": v.name, "sku": row.sku, "url": row.url}],
        "extra": {
            "catalog": row.key,
            "family": fam.id,
            "source": list(fam.sources),
            "license": v.licensing,
            "approximated": sorted(fam.approximated),
        },
    }
    if row.mass_g is not None:
        out["mass_kg"] = row.mass_g / 1000.0
        out["mass_source"] = "catalog"
    return {k: val for k, val in out.items() if val is not None}
