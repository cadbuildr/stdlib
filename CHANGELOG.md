# Changelog

All notable changes to `cadbuildr-stdlib` are listed here. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning](https://semver.org/). This file starts at 0.6.0;
earlier releases are listed on PyPI.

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
