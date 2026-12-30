"""Catalog framework: vendors, families, SKU tables, typed specs and BOM data.

A **vendor catalog** is data, not geometry. Each vendor module declares:

* a :class:`Vendor` (name, homepage, data policy, the ``LICENSING.md`` that
  says what may be stored about it, the catalog version);
* one :class:`Family` per product family — the parametric ``@part`` that
  models every SKU of the family, the public page each dimension was read
  from (``sources``), what had to be approximated (``approximated``) and when
  the data was last checked against the vendor (``last_verified``);
* a SKU table per family: ``{vendor part number: SkuRow}``, each row the
  family parameters of that SKU, its product URL, its datasheet URL and its
  typed specs (:data:`SPEC_FIELDS`: torque, speed, gear ratio, voltage,
  mass, bus, encoder...).

Geometry is a pure function of the family parameters, so the framework
scales the way ``cadbuildr.electronics.catalog.digikey`` does: thousands of
part numbers collapse onto a handful of templates. Vendor data that is not a
dimension or a published spec (prices, stock, descriptions, images, CAD
files) is **never** stored here; see each vendor's ``LICENSING.md``.

Lookup is global: :func:`lookup` (``"1120-0005-0144"`` -> row) and
:func:`from_sku` (-> a built part). A part number may be prefixed with its
vendor (``"gobilda:1120-0005-0144"``) when two vendors share a number.
:func:`select` queries specs across every vendor
(``select("peak_torque_nm>=40", "mass_kg<=1")``).

Vendors outside stdlib (one package per vendor, e.g.
``cadbuildr-vendor-myactuator``) register through the ``cadbuildr.catalogs``
entry-point group: installing the package is enough for :func:`lookup`,
:func:`select` and the manifest to see it (:func:`load_vendor_packages`).
"""

from __future__ import annotations

import operator
import re
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Tuple

from cadbuildr.stdlib.choices import closest

__all__ = [
    "BUSES",
    "GEAR_TYPES",
    "AmbiguousSku",
    "CatalogError",
    "ENTRY_POINT_GROUP",
    "Family",
    "SPEC_FIELDS",
    "OVERLAYS",
    "FIXINGS",
    "EXTENSIONS",
    "CABINET_KINDS",
    "SkuRow",
    "SpecField",
    "UnknownSku",
    "Vendor",
    "bom_for",
    "families",
    "family",
    "from_sku",
    "load_vendor_packages",
    "lookup",
    "register_family",
    "register_vendor",
    "select",
    "sku_table",
    "vendor",
    "vendors",
]

#: Entry-point group a vendor package registers under:
#: ``[project.entry-points."cadbuildr.catalogs"] myactuator = "cadbuildr.vendors.myactuator"``.
ENTRY_POINT_GROUP = "cadbuildr.catalogs"


class CatalogError(ValueError):
    """Base class of every error cadbuildr-catalogs raises on purpose."""


class UnknownSku(CatalogError, KeyError):
    """No registered vendor catalog lists this part number."""

    def __str__(self) -> str:  # KeyError would repr() the message
        return str(self.args[0]) if self.args else "unknown SKU"


class AmbiguousSku(CatalogError):
    """Several vendors list the same part number: prefix it with the vendor."""


# --------------------------------------------------------------------------- #
# Typed specs
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class SpecField:
    """One spec a vendor publishes per SKU: key, unit, value kind, meaning."""

    key: str
    unit: str
    kind: str  # "number" | "int" | "text" | "bool" | "list"
    doc: str
    #: Canonical values (text / list kinds): every vendor spells a bus or a
    #: gear type the same way, so ``select`` works across catalogs. Map the
    #: vendor's wording onto these in the vendor package; add a value here.
    values: Tuple[str, ...] = ()


#: Canonical communication buses (``bus`` spec).
BUSES: Tuple[str, ...] = (
    "CAN", "CAN FD", "EtherCAT", "RS485", "RS232", "TTL", "UART", "PWM",
    "I2C", "SPI", "USB", "Ethernet", "Modbus",
)  # fmt: skip
#: Canonical reduction types (``gear_type`` spec).
GEAR_TYPES: Tuple[str, ...] = (
    "planetary", "harmonic", "cycloidal", "direct-drive", "spur", "worm", "belt",
)  # fmt: skip

#: Canonical door-overlay variants of a concealed hinge (``overlay`` spec).
OVERLAYS: Tuple[str, ...] = ("full", "half", "inset")
#: Canonical ways a hinge / plate / fitting is fixed (``fixing`` spec).
FIXINGS: Tuple[str, ...] = (
    "screw-on", "press-in", "knock-in", "INSERTA", "EXPANDO", "clip", "dowel",
)  # fmt: skip
#: Canonical drawer-runner extension (``extension`` spec).
EXTENSIONS: Tuple[str, ...] = ("single", "partial", "full", "over")
#: Canonical cabinet kinds (``cabinet_kind`` spec).
CABINET_KINDS: Tuple[str, ...] = (
    "base", "wall", "high", "corner-base", "corner-wall", "sink-base",
    "appliance-base", "appliance-high", "top", "hood-wall",
)  # fmt: skip

#: Vendor-neutral spec keys. A row's ``specs`` may only use these keys
#: (a typo would otherwise silently drop out of :func:`select`); add a
#: field here, not in a vendor package, when a new vendor publishes a new
#: kind of value.
SPEC_FIELDS: Dict[str, SpecField] = {
    f.key: f
    for f in (
        SpecField(
            "rated_torque_nm", "N·m", "number", "continuous (rated) output torque"
        ),
        SpecField("peak_torque_nm", "N·m", "number", "peak / max output torque"),
        SpecField("rated_speed_rpm", "rpm", "number", "output speed at rated torque"),
        SpecField("max_speed_rpm", "rpm", "number", "no-load / max output speed"),
        SpecField(
            "gear_ratio", "", "number", "reduction ratio (input turns per output turn)"
        ),
        SpecField(
            "gear_type",
            "",
            "text",
            "reduction type",
            GEAR_TYPES,
        ),
        SpecField("voltage_v", "V", "number", "rated / input supply voltage"),
        SpecField("rated_current_a", "A", "number", "rated phase current"),
        SpecField("peak_current_a", "A", "number", "peak phase current"),
        SpecField("rated_power_w", "W", "number", "rated output power"),
        SpecField("torque_constant_nm_a", "N·m/A", "number", "output torque per amp"),
        SpecField("mass_kg", "kg", "number", "published mass"),
        SpecField(
            "bus", "", "list", "communication buses, e.g. ['CAN', 'EtherCAT']", BUSES
        ),
        SpecField(
            "encoder",
            "",
            "text",
            "encoder arrangement: single | dual | hall+incremental | absolute",
        ),
        SpecField("encoder_bits", "bit", "int", "output-side encoder resolution"),
        SpecField(
            "encoder_bits_input",
            "bit",
            "int",
            "motor-side encoder resolution (dual encoders)",
        ),
        SpecField("backlash_arcmin", "arcmin", "number", "output backlash"),
        SpecField("brake", "", "bool", "holding brake fitted"),
        SpecField("hollow_bore_mm", "mm", "number", "through-hole diameter for cables"),
        SpecField("outer_diameter_mm", "mm", "number", "largest housing diameter"),
        SpecField("length_mm", "mm", "number", "overall axial length"),
        # --- cabinetry: carcasses, hinges, runners -------------------------
        SpecField("width_mm", "mm", "number", "overall width, along X"),
        SpecField("depth_mm", "mm", "number", "overall depth, along Y (front to back)"),
        SpecField("height_mm", "mm", "number", "overall height / thickness, along Z"),
        SpecField("cabinet_kind", "", "text", "carcass / frame kind", CABINET_KINDS),
        SpecField("opening_angle_deg", "°", "number", "hinge opening angle"),
        SpecField("overlay", "", "text", "hinge arm: door overlay variant", OVERLAYS),
        SpecField("soft_close", "", "bool", "integrated soft-close damping"),
        SpecField("self_closing", "", "bool", "sprung (self-closing) hinge"),
        SpecField("fixing", "", "text", "how it is fixed to the panel", FIXINGS),
        SpecField(
            "plate_spacing_mm",
            "mm",
            "number",
            "hinge mounting-plate spacing (distance P in the overlay formula)",
        ),
        SpecField("load_kg", "kg", "number", "dynamic load rating"),
        SpecField("extension", "", "text", "drawer-runner extension", EXTENSIONS),
        SpecField(
            "drawer_side_max_mm",
            "mm",
            "number",
            "thickest drawer side the runner takes",
        ),
    )
}

#: Short names accepted by :func:`select` (``torque_nm`` = rated torque).
SPEC_ALIASES = {
    "torque_nm": "rated_torque_nm",
    "speed_rpm": "rated_speed_rpm",
    "ratio": "gear_ratio",
    "mass": "mass_kg",
    "voltage": "voltage_v",
}


def _check_specs(sku: str, specs: Mapping[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, value in specs.items():
        spec = SPEC_FIELDS.get(key)
        if spec is None:
            raise CatalogError(
                f"SKU {sku}: unknown spec {key!r}; known: {sorted(SPEC_FIELDS)} "
                "(add new kinds of value to cadbuildr.stdlib.catalogs.SPEC_FIELDS)"
            )
        if value is None:
            continue
        if spec.kind == "number":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise CatalogError(f"SKU {sku}: spec {key}={value!r} must be a number")
            value = float(value)
        elif spec.kind == "int":
            if isinstance(value, bool) or not isinstance(value, int):
                raise CatalogError(f"SKU {sku}: spec {key}={value!r} must be an int")
        elif spec.kind == "bool":
            if not isinstance(value, bool):
                raise CatalogError(f"SKU {sku}: spec {key}={value!r} must be a bool")
        elif spec.kind == "list":
            if isinstance(value, str) or not all(isinstance(v, str) for v in value):
                raise CatalogError(
                    f"SKU {sku}: spec {key}={value!r} must be a list of strings"
                )
            value = tuple(value)
        elif not isinstance(value, str):
            raise CatalogError(f"SKU {sku}: spec {key}={value!r} must be text")
        if spec.values:
            bad = [
                v
                for v in (value if spec.kind == "list" else (value,))
                if v not in spec.values
            ]
            if bad:
                raise CatalogError(
                    f"SKU {sku}: spec {key} value(s) {bad} are not canonical; use "
                    f"{list(spec.values)} (add a value to SpecField {key!r} in "
                    "cadbuildr.stdlib.catalogs.core)"
                )
        out[key] = value
    return out


# --------------------------------------------------------------------------- #
# Vendors, rows, families
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Vendor:
    """A vendor whose public catalog we model.

    ``data_policy`` is the one-line rule for this vendor (what we store,
    what we never store); ``licensing`` is the path of the vendor's full
    ``LICENSING.md`` from the distribution root, the same in the repo and the
    installed wheel (``cadbuildr/vendors/<id>/LICENSING.md``). ``step`` says how vendor CAD may be used:
    ``"user-download"`` (the user fetches it into their own cache, never
    redistributed), ``"none"`` (no vendor CAD at all). ``package`` is the
    distribution that ships the catalog and ``catalog_version`` its data
    version (both end up in every BOM line).
    """

    id: str
    name: str
    homepage: str
    data_policy: str
    licensing: str
    step: str = "user-download"
    notes: str = ""
    package: str = "cadbuildr-stdlib"
    catalog_version: str = ""

    def to_json(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "homepage": self.homepage,
            "data_policy": self.data_policy,
            "licensing": self.licensing,
            "step": self.step,
            "notes": self.notes,
            "package": self.package,
            "catalog_version": self.catalog_version,
        }


@dataclass(frozen=True)
class SkuRow:
    """One vendor part number: the family parameters that build it.

    ``params`` are the family template's inputs for this SKU (lengths in mm).
    ``url`` is the public product (or product-family) page; ``title`` is our
    own short designation (never the vendor's marketing copy).
    ``mass_g`` is set only when the vendor publishes it for that exact SKU
    (a ``mass_kg`` spec fills it in). ``specs`` are typed published values
    (:data:`SPEC_FIELDS`), ``datasheet`` the vendor's datasheet / drawing
    and ``cad_url`` the vendor's own CAD download link (a link only: the
    file is fetched by the user, see :func:`~.step_cache.download_step`).
    """

    vendor: str
    family: str
    sku: str
    title: str
    params: Mapping[str, Any]
    url: str
    mass_g: Optional[float] = None
    specs: Mapping[str, Any] = field(default_factory=dict)
    datasheet: Optional[str] = None
    cad_url: Optional[str] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "params", MappingProxyType(dict(self.params)))
        specs = _check_specs(self.sku, dict(self.specs or {}))
        if self.mass_g is None and "mass_kg" in specs:
            object.__setattr__(self, "mass_g", specs["mass_kg"] * 1000.0)
        elif self.mass_g is not None and "mass_kg" not in specs:
            specs["mass_kg"] = self.mass_g / 1000.0
        object.__setattr__(self, "specs", MappingProxyType(specs))

    @property
    def key(self) -> str:
        return f"{self.vendor}:{self.sku}"

    def spec(self, key: str, default: Any = None) -> Any:
        """One spec value (aliases allowed: ``torque_nm``, ``speed_rpm``...)."""
        return self.specs.get(SPEC_ALIASES.get(key, key), default)

    def to_json(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "vendor": self.vendor,
            "family": self.family,
            "sku": self.sku,
            "title": self.title,
            "params": dict(self.params),
            "url": self.url,
        }
        if self.mass_g is not None:
            out["mass_g"] = self.mass_g
        if self.specs:
            out["specs"] = {
                k: list(v) if isinstance(v, tuple) else v for k, v in self.specs.items()
            }
        if self.datasheet:
            out["datasheet"] = self.datasheet
        if self.cad_url:
            out["cad_url"] = self.cad_url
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
    ``last_verified`` is the ISO date the rows were last checked against the
    vendor's pages. A ``bom_only`` family (``cls=None``) has no geometry
    because the vendor publishes no dimensions: its rows are purchased BOM
    lines (``add_bom_line(asm, **bom_for(lookup(sku)))``), not parts.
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
    last_verified: Optional[str] = None
    bom_only: bool = False
    item_id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.cls is None and not self.bom_only:
            raise CatalogError(
                f"family {self.vendor}/{self.id}: give a template cls, or bom_only=True"
            )
        if self.last_verified is not None and not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}", self.last_verified
        ):
            raise CatalogError(
                f"family {self.vendor}/{self.id}: last_verified={self.last_verified!r} "
                "is not an ISO date (YYYY-MM-DD)"
            )

    @property
    def item(self) -> Optional[str]:
        if self.item_id:
            return self.item_id
        return None if self.cls is None else f"catalogs:{self.cls.__name__}"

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
            "last_verified": self.last_verified,
            "bom_only": self.bom_only,
            "skus": [r.to_json() for r in self.skus.values()],
            "grammar": self.grammar,
            "examples": list(self.examples),
        }


_VENDORS: Dict[str, Vendor] = {}
_FAMILIES: Dict[Tuple[str, str], Family] = {}
_PACKAGES_LOADED = False
_PACKAGE_ERRORS: Dict[str, str] = {}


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


def load_vendor_packages() -> Dict[str, str]:
    """Import every installed vendor package (entry-point group
    :data:`ENTRY_POINT_GROUP`) once, so its vendor and families register.

    Returns ``{entry point: error}`` for packages that failed to import (they
    are skipped, never fatal: one broken vendor must not hide the others).
    """
    global _PACKAGES_LOADED
    if _PACKAGES_LOADED:
        return dict(_PACKAGE_ERRORS)
    _PACKAGES_LOADED = True
    try:
        from importlib.metadata import entry_points
    except ImportError:  # pragma: no cover - Python < 3.8
        return {}
    try:
        eps = entry_points(group=ENTRY_POINT_GROUP)
    except TypeError:  # pragma: no cover - Python < 3.10 selection API
        eps = entry_points().get(ENTRY_POINT_GROUP, [])
    for ep in eps:
        try:
            ep.load()
        except Exception as exc:  # noqa: BLE001 - report, keep the others
            _PACKAGE_ERRORS[ep.name] = f"{type(exc).__name__}: {exc}"
    return dict(_PACKAGE_ERRORS)


def vendors() -> List[Vendor]:
    load_vendor_packages()
    return list(_VENDORS.values())


def _unknown_vendor(vendor_id: str) -> str:
    """Why this vendor can't be used, and what to do about it."""
    if vendor_id in _PACKAGE_ERRORS:
        return (
            f"vendor {vendor_id!r} is installed but its package failed to load: "
            f"{_PACKAGE_ERRORS[vendor_id]}"
        )
    close = closest(vendor_id, _VENDORS)
    hint = f"Did you mean {close[0]!r}? " if close else ""
    package = "cadbuildr-vendor-" + vendor_id.lower().replace("_", "-")
    return (
        f"unknown vendor {vendor_id!r}. {hint}Each vendor is a package of its own: "
        f"add {package!r} to the project's dependencies if you need this one. "
        f"Installed: {sorted(_VENDORS)}"
    )


def vendor(vendor_id: str) -> Vendor:
    if vendor_id not in _VENDORS:
        load_vendor_packages()
    try:
        return _VENDORS[vendor_id]
    except KeyError:
        raise CatalogError(_unknown_vendor(str(vendor_id))) from None


def families(vendor_id: Optional[str] = None) -> List[Family]:
    load_vendor_packages()
    return [f for (v, _), f in _FAMILIES.items() if vendor_id in (None, v)]


def family(vendor_id: str, family_id: str) -> Family:
    if (vendor_id, family_id) not in _FAMILIES:
        load_vendor_packages()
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
    load_vendor_packages()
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
        listed = [
            k
            for (v, _), f in _FAMILIES.items()
            if wanted_vendor in (None, v)
            for k in f.skus
        ]
        near = closest(text, listed)
        raise UnknownSku(
            f"no catalog lists part number {sku!r}"
            + (f" (vendor {wanted_vendor})" if wanted_vendor else "")
            + (f". Closest: {', '.join(map(repr, near))}" if near else "")
            + f". Vendors: {sorted(_VENDORS)}; find a part by its published "
            "specs with cadbuildr.stdlib.catalogs.select('torque_nm>=0.1')"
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
    if fam.bom_only:
        raise CatalogError(
            f"{row.key}: {fam.name} is a purchased part without published "
            "dimensions (no geometry). Add it to an assembly's BOM with "
            f"cadbuildr.bom.add_bom_line(assembly, **bom_for(lookup({row.key!r})))"
        )
    if fam.build is not None:
        if overrides:
            raise CatalogError(
                f"{row.key}: {fam.name} is built from its part number alone; "
                f"overrides {sorted(overrides)} are not supported"
            )
        return fam.build(row)
    return fam.cls(sku=row.sku, **overrides)


# --------------------------------------------------------------------------- #
# Spec queries
# --------------------------------------------------------------------------- #

_OPS: Dict[str, Callable[[Any, Any], bool]] = {
    ">=": operator.ge,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    "<": operator.lt,
    "=": operator.eq,
}
_SUFFIX = {"ge": ">=", "le": "<=", "gt": ">", "lt": "<", "eq": "==", "ne": "!="}
_COND = re.compile(r"^\s*([a-z_][a-z0-9_]*)\s*(>=|<=|==|!=|>|<|=)\s*(.+?)\s*$")


def _parse_value(key: str, text: Any) -> Any:
    if not isinstance(text, str):
        return text
    spec = SPEC_FIELDS[key]
    raw = text.strip().strip("'\"")
    if spec.kind in ("number", "int"):
        try:
            return float(raw)
        except ValueError:
            raise CatalogError(f"select: {key} needs a number, got {text!r}") from None
    if spec.kind == "bool":
        if raw.lower() in ("true", "yes", "1"):
            return True
        if raw.lower() in ("false", "no", "0"):
            return False
        raise CatalogError(f"select: {key} needs true/false, got {text!r}")
    return raw


def _condition(key: str, op: str, value: Any) -> Tuple[str, str, Any]:
    key = SPEC_ALIASES.get(key, key)
    if key not in SPEC_FIELDS:
        raise CatalogError(
            f"select: unknown spec {key!r}; known: {sorted(SPEC_FIELDS)} "
            f"(aliases: {sorted(SPEC_ALIASES)})"
        )
    return key, op, _parse_value(key, value)


def _matches(row: SkuRow, key: str, op: str, value: Any) -> bool:
    have = row.specs.get(key)
    if have is None:
        return False
    if SPEC_FIELDS[key].kind == "list":  # bus="EtherCAT": membership, case-blind
        hit = str(value).lower() in {str(v).lower() for v in have}
        return hit if op in ("==", "=") else (not hit if op == "!=" else False)
    if SPEC_FIELDS[key].kind == "text" and isinstance(value, str):
        have, value = str(have).lower(), value.lower()
    try:
        return bool(_OPS[op](have, value))
    except TypeError:
        return False


def select(
    *conditions: str,
    vendor: Optional[str] = None,
    family: Optional[str] = None,
    sort: Optional[str] = None,
    **where: Any,
) -> List[SkuRow]:
    """Every catalog row whose published specs satisfy all conditions.

    Conditions are strings (``"peak_torque_nm>=40"``, ``"mass_kg<=1"``,
    ``"bus==EtherCAT"``) or keywords (``peak_torque_nm__ge=40``,
    ``gear_type="harmonic"``, ``brake=False``) through ``**where``. Keys are :data:`SPEC_FIELDS`
    or an alias (``torque_nm`` = rated torque). A row that does not publish
    a spec never matches a condition on it. ``vendor`` / ``family`` narrow
    the search; ``sort`` orders by one spec (prefix ``-`` for descending),
    default by vendor then part number.

        select("torque_nm>=40", "mass_kg<=1.5", bus="EtherCAT")
    """
    load_vendor_packages()
    conds: List[Tuple[str, str, Any]] = []
    for text in conditions:
        m = _COND.match(str(text))
        if not m:
            raise CatalogError(
                f"select: cannot read condition {text!r}; write e.g. 'peak_torque_nm>=40'"
            )
        conds.append(_condition(*m.groups()))
    for name, value in where.items():
        key, _, suffix = name.partition("__")
        if suffix and suffix not in _SUFFIX:
            raise CatalogError(
                f"select: {name}: suffix must be one of {sorted(_SUFFIX)}"
            )
        conds.append(_condition(key, _SUFFIX.get(suffix, "=="), value))
    rows = [
        r
        for (v, fid), fam in _FAMILIES.items()
        if vendor in (None, v) and family in (None, fid)
        for r in fam.skus.values()
        if all(_matches(r, *c) for c in conds)
    ]
    if sort:
        desc = sort.startswith("-")
        key = SPEC_ALIASES.get(sort.lstrip("-"), sort.lstrip("-"))
        if key not in SPEC_FIELDS:
            raise CatalogError(f"select: cannot sort by unknown spec {key!r}")
        rows = [r for r in rows if r.specs.get(key) is not None]
        rows.sort(key=lambda r: r.specs[key], reverse=desc)
    else:
        rows.sort(key=lambda r: (r.vendor, r.sku))
    return rows


# --------------------------------------------------------------------------- #
# BOM (the cadbuildr-bom ``BomInfo`` contract, as a plain mapping)
# --------------------------------------------------------------------------- #


def bom_for(row: SkuRow) -> Dict[str, Any]:
    """The BOM data of one SKU, as a mapping ``cadbuildr.bom.as_bom_info``
    accepts (``part_number``, ``designation``, ``vendors``...).

    Returned as a dict so this library does not depend on ``cadbuildr-bom``:
    family parts return it from ``__bom__()``, which the BOM builder calls;
    a BOM-only row goes in with ``add_bom_line(assembly, **bom_for(row))``.
    No price is set: prices are vendor data we do not store. ``extra``
    carries the catalog key, datasheet, catalog package + version and the
    family's ``last_verified`` date, so a BOM line can be traced back to the
    exact catalog data it came from.
    """
    v = vendor(row.vendor)
    fam = family(row.vendor, row.family)
    extra: Dict[str, Any] = {
        "catalog": row.key,
        "family": fam.id,
        "source": list(fam.sources),
        "license": v.licensing,
        "approximated": sorted(fam.approximated),
        "catalog_package": v.package,
    }
    if v.catalog_version:
        extra["catalog_version"] = v.catalog_version
    if fam.last_verified:
        extra["last_verified"] = fam.last_verified
    if row.datasheet:
        extra["datasheet"] = row.datasheet
    if row.specs:
        extra["specs"] = {
            k: list(val) if isinstance(val, tuple) else val
            for k, val in row.specs.items()
        }
    out: Dict[str, Any] = {
        "part_number": row.sku,
        "designation": f"{v.name} {row.title}",
        "category": fam.category or None,
        "procurement": "buy",
        "material": fam.material,
        "finish": fam.finish,
        "vendors": [{"vendor": v.name, "sku": row.sku, "url": row.url}],
        "extra": extra,
    }
    if row.mass_g is not None:
        out["mass_kg"] = row.mass_g / 1000.0
        out["mass_source"] = "catalog"
    return {k: val for k, val in out.items() if val is not None}
