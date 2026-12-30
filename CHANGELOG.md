# Changelog

All notable changes to `cadbuildr-stdlib` are listed here. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning](https://semver.org/). This file starts at 0.6.0;
earlier releases are listed on PyPI.

## [Unreleased]

## [0.6.7] - 2026-12-30

### Added

- An unknown vendor (`from_sku("pololu:994")` without its catalog) names the
  package to add, such as `cadbuildr-vendor-pololu`. A catalog that is installed
  but fails to load says why.
- `cadbuildr.stdlib.choices`: `pick(name, value, valid)` returns a valid value
  or raises `UnknownChoice` (a `ValueError` and a `KeyError`) that names the
  closest valid values and lists them. A number and its text are the same
  choice.
- Every part and assembly docstring has a runnable example, its frame and its
  interface names, and every input a description with its unit.
- Tolerance stack-ups in `cadbuildr.stdlib.standards`: `stack_up` gives the
  worst case, the RSS range, the reject rate and which dimension to tighten;
  `dimension` takes ± limits, an ISO 286 zone or the ISO 2768-1 default;
  `simulate` samples a gap that is not a plain sum.

### Changed

- A size, model or thread outside its table is refused with the closest valid
  values and the whole list; an unknown part number names the closest ones.
- The quick starts begin with a whole assembly (`MotorBeltDrive`).

## [0.6.6] - 2026-12-27

### Added

- `CountersunkSocketScrew("M2")`, with a DIN 7991 head.

## [0.6.5] - 2026-12-27

### Added

- `CountersunkSlottedScrew` in M2 and M2.5 (ISO 2009).
- `CountersunkSocketScrew(series="DIN 7991")`: the smaller head, M3 to M12.
- `HeatSetInsert(variant=...)`: the `short` and `voron` rows of the insert
  chart, next to `standard`.
- `DeepGrooveBearing("MR85")`: 5 x 8 x 2.5 mm.

## [0.6.4] - 2026-12-23

### Added

- Cabinetry spec fields in `SPEC_FIELDS`: `width_mm`, `depth_mm`,
  `height_mm`, `cabinet_kind`, `opening_angle_deg`, `overlay`,
  `soft_close`, `self_closing`, `fixing`, `plate_spacing_mm`, `load_kg`,
  `extension`, `drawer_side_max_mm`, with canonical values `OVERLAYS`,
  `FIXINGS`, `EXTENSIONS` and `CABINET_KINDS`, so
  `select(opening_angle_deg__ge=110, soft_close=True)` works across hinge
  catalogs.

### Changed

- **Breaking for code that reads a piping part's `__bom__()` directly**
  (coming from 0.6.1): `name` is now `extra["kind"]`, `estimated` (a list) is
  now text in `notes`, and a valve's `face_to_face_mm` is now
  `extra["face_to_face_mm"]`. Records also have a `designation`, and `Pipe`
  records are stock lines with `stock` and `cut_length`.
  `FlangedJoint.bom()` rows keep their `name`.
- Require cadbuildr-foundation >=0.4.0: `standards.materials` imports
  `cadbuildr.foundation.materials`, which 0.3 lacks.

## [0.6.2] - 2026-12-19

### Fixed

- Piping parts' `__bom__()` records use only `cadbuildr-bom` contract
  fields: `designation`, `notes` (from `estimated`) and `extra` (`kind`,
  valve `face_to_face_mm`), so `cadbuildr.bom.build_bom` accepts any piped
  assembly. `FlangedJoint.bom()` rows keep their `name`.
- `Pipe` BOM records are stock lines: `procurement="stock"`, `stock` (size and
  schedule) and `cut_length`.

## [0.6.1] - 2026-12-10

Typed catalog specs, `select()` and vendor packages. The vendor catalog
packages (`cadbuildr-vendor-*`) need 0.6.1.

### Added

- Vendor packages: a separate distribution registers its vendor through the
  `cadbuildr.catalogs` entry point (`load_vendor_packages`; import errors
  are reported in the manifest, never fatal).
- Typed specs per SKU (`SkuRow.specs`, keys from `SPEC_FIELDS`: torque,
  speed, gear ratio / type, voltage, currents, mass, bus, encoder, backlash,
  brake...), `SkuRow.datasheet` / `cad_url`, `Family.last_verified`,
  `bom_only` families (purchased lines without geometry) and `item_id`,
  `Vendor.package` / `catalog_version`.
- `select(...)` over specs (`"peak_torque_nm>=40"`, `mass_kg__le=1`,
  `sort="-peak_torque_nm"`) and `python -m cadbuildr.stdlib.catalogs select`.
  `bom_for` carries the datasheet, catalog package + version and
  `last_verified`; `download_step` defaults to the row's `cad_url`.
- Canonical spec values: `BUSES` and `GEAR_TYPES` (`SpecField.values`); a
  vendor's own wording ("CAN BUS", "Harmonic Drive") is mapped onto them in
  the vendor package, so `select(bus="CAN")` works across catalogs.
- `cadbuildr.stdlib.standards.BoltCircle`: `count` holes on a pitch circle
  (`.key` like `6xM3@PCD26`, `.points()`, tap drill / clearance from the
  thread tables), shared by actuator flanges, hubs and motor faces.
- `DeepGrooveBearing`: thin-section 6802, 6803, 6804 and 6805 rows; 6804
  carries a catalogue mass and a US vendor in `__bom__`.

### Changed

- `gearbox`: the spur gear stage takes bearings with bores up to 12 mm
  (`STAGE_BEARINGS`) and sizes its plates from them, so larger rows in the
  bearing table do not resize existing stages.

## [0.6.0] - 2026-12-09

Standard and vendor parts live in stdlib. Works with
`cadbuildr-foundation` 0.4 (0.5.0 required `<0.4`).

### Added

- `cadbuildr.stdlib.catalogs` (new): goBILDA channels, grid plates, hubs, mounts, beams, Yellow Jacket
  motors, REX shafts and bearings by SKU; HIWIN MGN rails and blocks from
  their model codes; MISUMI linear shafts from part numbers; `CatalogItem`
  for any part number; `from_sku`, `lookup`, `vendor_manifest`. Vendor STEP
  files are downloaded by the user into their own cache, never shipped.
- `cadbuildr.stdlib.power_transmission.drives` (was the open
  `cadbuildr-drives` repository): synchronous belts and pulleys
  (GT2, HTD, T, MXL / XL / L), roller chain and sprockets (ANSI B29.1,
  ISO 606), V-belt sheaves (ISO 4184, DIN 7753), rigid / jaw / bellows /
  Oldham / disc couplings, keyed shafts, parallel keys, clamp collars, motor
  belt and chain drives, and their calculators.
- `cadbuildr.stdlib.piping` (new): ASME B36.10M / B36.19M, EN 10220, ASTM B88 and
  D1785 pipe and tube; B16.9 butt-weld fittings; B16.5 flanges with B16.20 /
  B16.21 gaskets, studs and nuts, `bolt_up`, `FlangedJoint`; B16.11 forged
  fittings and NPT; B16.10 valve envelopes; `PipeEnd` interfaces and line
  specs.
- Library entry points `stdlib.catalogs`, `stdlib.drives` and
  `stdlib.piping`; their items have the explicit ids
  `stdlib.catalogs:<Class>`, `stdlib.drives:<Class>` and
  `stdlib.piping:<Class>`.
  stdlib's own items keep `stdlib:<Class>`.

### Deprecated

- The imports `cadbuildr.catalogs` and `cadbuildr.drives` point at the new
  modules (same module objects, a `DeprecationWarning`) and are removed in
  the next release.
