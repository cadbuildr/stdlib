# Vendor catalogs (`cadbuildr.stdlib.catalogs`)

The sub-library `stdlib.catalogs`, installed with `cadbuildr-stdlib`.

Third-party vendor catalogs for CADbuildr, **data-driven**: one parametric
`@part` per product family (with interfaces and anchors, so parts join with
`assembly.connect`), SKU tables that map a vendor part number to the family's
parameters (product URL, source pages, what had to be approximated), BOM data
through the `cadbuildr-bom` contract (`__bom__()` gives part number, vendor,
URL), and optional vendor STEP geometry that the **user** downloads into their
own cache (never committed, never redistributed).

Vendors: **goBILDA** (the 8 mm grid / 14 mm bore pattern system, SKU
tables), **HIWIN** (MGN linear guides, model codes parsed from the published
grammar) and **MISUMI** (straight linear shafts, part numbers parsed). Any
part number also works through the one generic item `CatalogItem`.

| Item | Family | SKUs | Interfaces |
|---|---|---|---|
| `GoBildaChannel` | 1120 U-Channel, 1121 Low-Side, 1143 Mini Low-Side | 69 | `GoBildaPatternThru` on `web_<i>`, `web_<i>_r90`, `side_l_<i>`, `side_r_<i>` |
| `GoBildaGridPlate` | 1116 aluminium, 1117 / 1127 polycarbonate | 17 | `GoBildaPatternThru` on `top_<ix>_<iy>`, `bottom_<ix>_<iy>` |
| `GoBildaSonicHub` | 1309 Sonic Hub (8 mm REX, 8 mm round, 6 mm D) | 3 | `GoBildaPatternTapped("16")` on `face`, `Bore` on `bore` |
| `GoBildaNemaMount` | 1700 face-tapped stepper mounts (NEMA 8 / 11 / 14 / 17) | 4 | `GoBildaPatternTapped("32")` on `mount`, `NemaFace` on `motor` |
| `GoBildaSquareBeam` | 1106 square beam | 21 | `GoBildaPatternThru("1")` on every hole, `GoBildaPatternTapped("1")` on `end_a`/`end_b` |
| `GoBildaYellowJacket` | 5203 Yellow Jacket gear motors | 11 | `GoBildaPatternTapped("16")` on `face`, `Shaft(8)` on `shaft` |
| `GoBildaRexShaft` | 2106 8 mm REX shafts | 28 | `Shaft(8)` on `axis` |
| `GoBildaFlangedBearing` | 1611 flanged bearings | 2 | `BearingFace` on `flange` (channel `seat_*`), `Bore(8)` on `bore` |
| `GoBildaMotorFrame` | demo assembly: channel + leg + mount + stdlib stepper + hub | — | built by `connect` only |
| `GoBildaDriveModule` | demo assembly: channel + Yellow Jacket + hub + bearings + axle | — | built by `connect` only |
| `HiwinMgnRail` / `HiwinMgnBlock` / `HiwinLinearGuide` | HIWIN MGN 7/9/12/15 (`MGNR12R250`, `MGN12H`, `MGN12H2R400`) | grammar | `HiwinRailTrack` / `HiwinBlockSeat` (slider), `PlaneFace` on block `top` |
| `MisumiLinearShaft` | MISUMI SFJ / SSFJ / PSFJ / PSSFJ / PSFG (`PSFJ8-150`) | grammar | `RodAxis` (stdlib LMxUU slides on it), `RodEnd` on both ends |
| `CatalogItem` | any part number of any vendor | all | re-exposes the part's interfaces |

```python
from cadbuildr.foundation import show
from cadbuildr.stdlib.catalogs import from_sku, lookup, vendor_manifest, GoBildaMotorFrame

show(from_sku("1120-0009-0240"))          # a 9-hole goBILDA U-channel
lookup("1309-0016-4008").url               # its product page
frame = GoBildaMotorFrame(motor_mount="1700-0016-0014")
assert frame.check() == []                 # every part placed by an interface
vendor_manifest("gobilda")                 # families, SKUs, sources, approximations, policy
```

```bash
python -m cadbuildr.foundation.library manifest cadbuildr.stdlib.catalogs   # library items
python -m cadbuildr.stdlib.catalogs manifest gobilda                         # per-vendor catalog section
python -m cadbuildr.stdlib.catalogs lookup 1700-0016-0017
```

Vendor STEP (optional, your own use only): download the file from the
vendor's product page yourself, then
`cadbuildr.stdlib.catalogs.store_step("1309-0016-4008", "~/Downloads/file.step")`
and build with `use_vendor_step=True`. The file lives in
`~/.cache/cadbuildr/catalogs/<vendor>/` (`CADBUILDR_CATALOGS_CACHE` overrides).
