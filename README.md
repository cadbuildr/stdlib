# CADbuildr Stdlib

## Summary

Standard library of reusable, parametric CAD parts built on top of
[`cadbuildr-foundation`](https://pypi.org/project/cadbuildr-foundation/) — screws,
nuts, washers, inserts, pins, standoffs, bearings, rails, gears, racks, motors,
servos, pulleys, extrusions and more, grounded in DIN/ISO standards and common
hardware-store sizes. Every item is a `cadbuildr.foundation.library`
configurable (`@part` / `@assembly` with typed inputs and named
configurations), carries named **anchors** and typed **interfaces**, and is
placed with joints / `assembly.connect(...)` / the connection helpers — never by
transform math.

**Browse and configure every part in your browser →
[cadbuildr.github.io/stdlib](https://cadbuildr.github.io/stdlib/)** (the
catalogue manifest made visual; `github-io/`).

```bash
pip install cadbuildr-stdlib
```

```python
from cadbuildr.foundation import show
from cadbuildr.stdlib.fasteners import DIN912Screw, HexNut, HeatSetInsert, SetScrew
from cadbuildr.stdlib.bearings import DeepGrooveBearing, PillowBlock
from cadbuildr.stdlib.linear_motion.rails import LinearRail, RailCarriage
from cadbuildr.stdlib.power_transmission.gears import SpurGear, GearRack, mesh_rack
from cadbuildr.stdlib.examples import rack_and_pinion

show(DIN912Screw(size="M8", length=30))
show(rack_and_pinion(angle=0.5))
```

| Category | Items |
|---|---|
| Fasteners | DIN 912 / ISO 4762 cap, DIN 933/931 hex bolt, ISO 7380 button, DIN 7991 countersunk socket, DIN 84 / 963 slotted, ISO 7045 pan head, ISO 4026-4029 set screws, wood screws; hex / thin / nylon-lock / square / wing / T-slot nuts; DIN 125 / 127 / 9021 washers; threaded rods; heat-set inserts; ISO 8734 dowel pins; hex standoffs; DIN 471 / 472 circlips |
| Bearings | deep groove 6xx/68xx, flanged F6xx, thrust 511xx, KP pillow blocks |
| Linear motion | smooth rods, LMxUU bearings, SK shaft supports, T8 lead screw + nut, MGN7–15 and HGR15/20 rails + carriages, V-wheels |
| Power transmission | spur gears, gear racks, GT2 pulleys / idlers / closed belts, clamp couplings, shafts, shaft collars; `power_transmission.drives`: synchronous belts (GT2, HTD, T, MXL/XL/L), roller chain and sprockets, V-belt sheaves, jaw / bellows / Oldham / disc couplings, keyed shafts, whole drives |
| Process piping | `piping`: ASME / EN / ASTM pipe and tube, B16.9 butt-weld fittings, B16.5 flanges with gaskets and bolting, B16.11 forged fittings and NPT, B16.10 valve envelopes, `PipeEnd` interfaces |
| Vendor catalogs | `catalogs`: goBILDA, HIWIN MGN, MISUMI shafts by part number, `CatalogItem` for any SKU |
| Actuators | NEMA 14/17/23 steppers, SG90 / MG90S / MG996R servos + horns |
| Profiles | 2020 / 2040 T-slot extrusion, round tube (`tube_tee`), B36.10M steel pipe (NPS, Sch 40 / 80) |
| Fittings | EN 1092-1 PN10/16 and ASME B16.5 Class 150 flanges, BSP G port boss, G1/4 stop plug, hose barb — all carrying a `Port` interface |
| Kits | motion-kit plates / carriages / brackets, spur gear stage + gearbox plates |

Connection helpers: `connect_with_screw` (incl. `into=` tapped hole in the part
underneath), `connect_with_bolt_and_nut`, `connect_heat_set_insert`,
`mesh_gears` (`driver_joint=` couples a gear train by `GearRelation`), `mesh_rack`
(rack-and-pinion joint relation), `belt_drive` (pulley pair + GT2 belt), `mount_carriage`,
`tube_tee`. Worked examples: `cadbuildr.stdlib.examples` (`bolted_plate`,
`motor_leadscrew_stack`, `gear_pair`, `rack_and_pinion`, `rail_slide`,
`pcb_on_standoffs`).

The machine-readable list is the library manifest:

```bash
python -m cadbuildr.foundation.library manifest cadbuildr.stdlib
```

(`cadbuildr.stdlib.catalog.get_catalog_manifest()` is the showcase's view of
the same registry.) What belongs here vs a domain library:
[`STDLIB_PROMOTION_CRITERIA.md`](STDLIB_PROMOTION_CRITERIA.md). Agent-facing
usage: [`SKILL.md`](SKILL.md).

## Vendor catalogs (`cadbuildr.stdlib.catalogs`)

Was `cadbuildr-catalogs` (library id `catalogs`, never on PyPI); now the
sub-library `stdlib.catalogs`.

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

## Drives (`cadbuildr.stdlib.power_transmission.drives`)

Was the open `cadbuildr-drives` repository; now the sub-library
`stdlib.drives`, installed with `cadbuildr-stdlib`.

Power transmission (`import cadbuildr.stdlib.power_transmission.drives`,
library id `stdlib.drives`): timing belts and pulleys,
roller chain and sprockets, V-belt sheaves, couplings, keyed shafts and
collars, whole drives, and the calculators behind them. Every part is built
from its standard's geometry, every option builds, bad inputs raise named
errors, and drives report ratio, torque and teeth in mesh.

| Family | Items | Standard / source |
|---|---|---|
| Synchronous belts | `SyncPulley`, `BeltIdler`, `SyncBelt` (`SyncBeltLoop` for any path) | GT2 2/3/5 mm (Gates PowerGrip GT2), HTD 3M/5M/8M (ISO 13050 H, Gates HTD), T2.5/T5/T10 (DIN 7721), MXL/XL/L (ISO 5296 belts, ISO 5294 pulleys) |
| Roller chain | `Sprocket` (hub type A / B), `RollerChain` (`ChainLoop`) | ANSI B29.1 #25, #35, #40, #50, #60; ISO 606 06B, 08B, 10B; ISO 606 tooth form |
| V-belts | `VSheave` | ISO 4184 A/B/C, DIN 7753 SPZ/SPA; grooves ISO 4183 / DIN 2211 |
| Couplings | `RigidCoupling`, `JawCoupling` (+ `JawHub`, `JawSpider`), `BellowsCoupling`, `OldhamCoupling` (+ hub / disc), `DiscCoupling` (+ hub / pack) | Lovejoy L-type sizes; servo-coupling sizes typical of Ruland / MISUMI (Estimated) |
| Shafts | `KeyedShaft`, `ParallelKey`, `ClampCollar` (clamp, one / two piece) | DIN 6885-1 keys, DIN 471 grooves, ISO 4762 screw seats |
| Drives | `MotorBeltDrive`, `ChainDrive`; demos `GT2XYBeltPath`, `ChainDrivePair` | stdlib NEMA steppers |

- **Real geometry.** Pulley grooves are the profile's section (ISO 5294
  Table 2 straight-sided grooves with their radii for MXL / XL / L;
  round-bottomed grooves for HTD / GT2) on the outside diameter
  `z p / pi - 2 PLD`. Belts are closed loops of real teeth laid on the pitch
  path around 2+ wheels (pulleys inside the loop, back-side idlers outside).
  Sprockets carry the ISO 606 seating and flank arcs, tip diameter and tooth
  width. Chains are real links: inner / outer plates, rollers, pin heads,
  with rollers at chord = pitch round the sprockets. Hollow parts are hollow
  (bellows, collars, every bore), bores are chamfered, keyways and
  set screws are cut.
- **Exact lengths.** `SyncBelt` solves the centre distance for a tooth count
  (GT2 200T on 20T + 20T is exactly 400 mm at C = 180 mm); `RollerChain`
  solves the centre distance where the chain closes exactly (within a few
  microns of the ISO 10823 formula); assemblies place a tensioner (or slide
  the motor) so the belt's pitch length fits exactly.
- **Checks.** `__checks__` on belts (teeth in mesh below 6 on a driving
  pulley), pulleys / sprockets (minimum teeth per profile), chains (odd
  pitch count needs an offset link; wrap < 120 deg), sheaves (below the
  section's minimum diameter), and drive assemblies (an `info` report).
- **Mating.** Hubs carry foundation `Bore` (on `Shaft`: slide with
  `offset`, clock with `angle`); shafts `Shaft` / `ShaftEnd` / `Keyseat`;
  keys `KeyFace`; belts and chains wrap their first wheel through
  `BeltDatum` <-> `PitchPlane` (same system and profile only); coupling
  pieces meet on `CouplingFace` / `CouplingSeat` with clock symmetry.
- **BOM.** Every part has `__bom__()` (designation, standard, material,
  nominal volume and mass).

```python
from cadbuildr.foundation import show
from cadbuildr.stdlib.power_transmission.drives import MotorBeltDrive, calc

drive = MotorBeltDrive(profile="GT2-2M", teeth_driver=20, teeth_driven=60, center_distance=120)
print(drive.report().data["output_torque_nm"], drive.check())
show(drive)

calc.center_distance_for_belt(400, 12.73, 25.46)   # GT2 200T on 20T + 40T
calc.chain_length_pitches(15, 30, 250, 12.7)       # #40 chain
```

```bash
python -m cadbuildr.foundation.library manifest cadbuildr.stdlib.power_transmission.drives
echo '{"item": "stdlib.drives:SyncPulley", "inputs": {"profile": "HTD5M", "teeth": 30, "bore": 14}}' | python -m cadbuildr.foundation.library eval
```

Agent recipes: [`SKILL.md`](SKILL.md).

#### Simplifications that remain

| Simplification | Why | What would fix it |
|---|---|---|
| Pulley grooves are the nominal section wrapped on the OD, not the per-diameter generated involute (ISO 5294 / ISO 13050 define the flank by the generating rack). | No polygon boolean in the library to sweep the rack envelope. | A rack-envelope generator (numeric min-radius envelope) per tooth count. |
| T-series groove widths / depths / angle, HTD / GT2 tooth widths and radii, GT2 3 / 5 mm tip radii are Estimated (see `tables.py`). | DIN 7721-2, ISO 13050 H / R tables are paywalled; values come from datasheets and scaling. | Check against the purchased standards / Gates drawings. |
| Set-screw and clamp-screw threads are cosmetic (tap-drill hole + `ScrewHole(thread=True)`, major / minor diameters in `part.threads`). | Helical internal threads are slow to render and add nothing to fit. | Foundation cosmetic-thread op (thread annotation on a hole face). |
| Chains are solid where the assembled chain is solid (pins / bushings merged into plates and rollers); plate waist 0.86 h and pin-head height are Estimated. | One part per chain keeps a 100-link chain at ~8 operations. | Separate link parts once foundation has fast component patterns along a path. |
| Sprocket tooth side relief is a straight bevel, not the ISO 606 rx = p arc. | Lathe profile with straight edges only. | Arc edges in the lathe profile (CompactPolygon lowering is slow today). |
| No V-belt loop part (sheaves and formulas only). | The trapezoid section must sweep round the sheaves; Sweep along a closed planar path is not used by any library yet. | Partial `Lathe` arcs + straight extrusions per span, verified in the kernel. |
| Coupling dimensions other than Lovejoy OD / length / max bore are typical catalogue values (Estimated). | No standard covers servo couplings. | Vendor-specific tables (Ruland, MISUMI) as presets. |
| Volumes are nominal (computed from the operations), not kernel-measured. | No kernel in the Python test environment. | Kernel-side volume / bbox checks in the QA bridge. |

## Tags

cad, python, library, parts-catalog, fasteners, bearings, linear-motion, gears, motors, fittings, seals, interfaces

## Status

green

## Guidelines

- Declare every item with `@part` / `@assembly`: typed inputs, category, catalog_id, docstring Args.
- Dimensions come from a standard's table keyed by designation; unknown keys raise naming choices.
- Every part has anchors (+Z = outward normal or axis) and an interface where a type exists.
- Place parts with joints, `assembly.connect` and connection helpers — never translate / tf=.
- New items need an anchor contract in tests/test_anchors.py; every option must build a DAG.
- Units are millimetres; rotational parts are built along +Z from z=0.
- Keep the public API backward-compatible: deprecate (DeprecationWarning), do not break.

## Dependencies

### Upstream

- `cadbuildr-foundation`
- vendor STEP files the **user** downloads into their own cache (`stdlib.catalogs`, never committed)

### Downstream

- `cadbuildr-woodworking` (wood screws, connections)
- `cadbuildr-electronics`
- `cadbuildr-frames` (`frames.tslot`, aluminium extrusion interop)
- `cadbuildr-robotics` (gears, bearings, shafts, lead screws, pipe threads, seals)
- `cadbuildr-fluids` (pump ports and seals: `Port`, flanges, G threads, EN 12756)
- `cadbuildr-mep` (pipe threads)
