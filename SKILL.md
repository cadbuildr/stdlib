---
name: cadbuildr-stdlib
description: "Covers the cadbuildr.stdlib parts catalog: fasteners, bearings, rails, gears, motors, drives, pipe fittings, vendor SKUs. Read before placing standard hardware."
---

# cadbuildr-stdlib

The parts catalog every project stands on. **Never model standard
hardware by hand: import it.**

## Quick start

`pip install cadbuildr-stdlib` (pulls `cadbuildr-foundation`). Start from a
whole assembly when there is one, and set its options. A stepper with a belt
reduction:

```python
from cadbuildr.foundation import show
from cadbuildr.stdlib.power_transmission.drives import MotorBeltDrive

drive = MotorBeltDrive(motor="NEMA17", profile="GT2-2M", teeth_driver=20,
                       teeth_driven=60, center_distance=120, driven_bore=8)
print(drive.check())
show(drive)
```

Same place: `ChainDrive`, `JawCoupling`, `OldhamCoupling`; `GearStage` in
`cadbuildr.stdlib.gearbox`, `FlangedJoint` in `cadbuildr.stdlib.piping`.
A bought part by its number: `from_sku("gobilda:1120-0005-0144")`, found with
`select(vendor="gobilda")`, both in `cadbuildr.stdlib.catalogs`.

## Single parts and bolted joints

```python
from cadbuildr.stdlib.fasteners import (
    DIN912Screw, HexBolt, HexNut, DIN125Washer, HeatSetInsert,
    connect_with_screw, connect_with_bolt_and_nut, connect_heat_set_insert,
)
from cadbuildr.stdlib.bearings import DeepGrooveBearing
from cadbuildr.stdlib.linear_motion.rails import LinearRail, RailCarriage, mount_carriage
from cadbuildr.stdlib.power_transmission.gears import SpurGear, mesh_gears
from cadbuildr.stdlib.actuators.stepper_motors.nema_stepper_part import StepperMotor
```

An M8 bolt, two washers and a nut through an 8 mm plate:

```python
from cadbuildr.foundation import Assembly, Extrusion, Part, Sketch, make_anchor, show
from cadbuildr.stdlib.common import rectangle_shape
from cadbuildr.stdlib.fasteners import DIN125Washer, HexBolt, HexNut, connect_with_bolt_and_nut

plate = Part()
plate.add_operation(Extrusion(rectangle_shape(Sketch(plate.xy()), 40, 40), 8))
plate.add_anchor(make_anchor("hole", (0.0, 0.0, 8.0)))  # top face, +Z out

asm = Assembly()
asm.add_component(plate)
connect_with_bolt_and_nut(
    asm, HexBolt("M8", 30), HexNut("M8"), plate.anchor("hole"),
    grip=8, head_washer=DIN125Washer("M8"), nut_washer=DIN125Washer("M8"),
)
print(asm.check())
show(asm)
```

Gotchas:

- Sizes are table keys (`"M3"`, `"608"`, `"MGN12"`, `"SG90"`); a wrong
  key's `ValueError` lists the valid ones.
- Place with anchors, interfaces and the helpers below, never transforms.
  One joint per component, after its parent; keep the part handles.
- Before building a substitute, list what exists:
  `python -m cadbuildr.foundation.library manifest cadbuildr.stdlib`.
- Verify: run `assembly.check()`, then `show(...)` and look (a wood screw
  has a point, a machine screw does not; a nut sits on the far face, not in
  the plate; rack teeth sit in the pinion's gaps).

## Place parts with interfaces and anchors, not transforms

Every part has named **anchors** (+Z = outward normal of a face, or the
part axis) and typed **interfaces** on its mating sites. Prefer
`assembly.connect(a.interface(x), b.interface(y))`: the mate rule picks
the joint and checks sizes; `assembly.check()` reports what is left.

```python
asm.ground(motor)
asm.connect(motor.interface("shaft_tip"), coupling.interface("bore_a_stop"))  # ShaftEnd -> Bore
asm.connect(screw.interface("end_a"), coupling.interface("bore_b_stop"))
asm.connect(screw.interface("axis"), nut.interface("axis"), offset=120)       # Shaft <-> Bore
asm.connect(carriage.interface("datum"), rail.interface("datum"), offset=80)  # RailBlock <-> RailTrack
```

| Part | Anchors (interfaces) |
|---|---|
| Screws & bolts | `head_seat` (ScrewHead), `tip` (ScrewTip) |
| Nuts, washers | `bottom` (NutSeat), `top`, `axis` (washers: `top` ScrewHole) |
| `DeepGrooveBearing`, `FlangedBearing`, `ThrustBearing` | `bottom` / `top` (BearingFace), `axis` (Bore); flanged + `flange_seat` |
| `HeatSetInsert` | `top` (tapped ScrewHole), `seat` (InsertBody), `bottom`, `axis` |
| `DowelPin`, rods, shafts, `RoundTube` | `end_a` / `end_b` (ShaftEnd / RodEnd), `axis` (Shaft / RodAxis) |
| `HexStandoff` | `bottom` / `top` (NutSeat), male-female + `stud_tip` (ScrewTip) |
| `PillowBlock`, `ShaftSupport` | `bottom` (PlaneFace), `axis` (Bore; +Z = part +Y), `mount_hole_0/1` (ScrewHole); SK: `rod_hole` (RodHole) |
| `LinearRail` | `datum` (RailTrack: +Z along rail, +X up), `bottom`, `top`, `mount_hole_<i>` (ScrewHole at the counterbore floor) |
| `RailCarriage` | `datum` (RailBlock, block centre), `top` (PlaneFace), `mount_hole_0..3` (tapped) |
| `SpurGear` / `GearRack` | `pitch_plane`, `axis` (Bore) / `slide`, `back`, `end_a`, `end_b` |
| `StepperMotor` | `mount_face` (NemaBody), `shaft` (Shaft), `shaft_tip`, `mount_hole_0..3` |
| `Servo` | `mount_face` (ears, outward -Z), `shaft` (Shaft), `horn` (ShaftEnd), `mount_hole_0/1` |
| `ServoHorn` | `spline_stop` (Bore: `connect(servo.interface("horn"), horn.interface("spline_stop"))`), `arm_tip_<i>` |
| `ShaftCollar` | `axis` (Bore, slides on a Shaft by `offset`), `bottom` / `top` (PlaneFace), `set_screw` or `clamp_screw` (ScrewHole) |
| `ExternalCirclip` / `InternalCirclip` | `axis` (Bore d1 on a shaft / Shaft d1 in a bore), `bottom` / `top` |
| `GT2Idler`, `GT2Belt` | idler: `belt_plane`, `axis` (Bore) / belt: `pulley_a`, `pulley_b`, `back` |
| `VWheel` | `axis` (Bore 5), `contact` (V ridge tip, +Z radial) |
| `AluExtrusion` | `end_a`, `end_b`, `axis`, `slot_*` (TSlot); `slot_anchor(name, at=)` slides along |
| `Flange` | `face` (Port flange, clocks by bolt count), `weld_end` (Port weld), `bolt_<i>` (ScrewHole) |
| `SteelPipe` | `end_a` / `end_b` (ShaftEnd), `axis` (Shaft), `weld_a` / `weld_b` (PortEnd weld) |
| `ThreadedPortBoss` | `port` (Port thread, e.g. G1/4), `base` (PlaneFace) |
| `HoseBarb`, `PortPlug` | `seat` (PortEnd thread, collar underside); barb `hose_end` (PortEnd barb = hose ID), plug `top` |

## Connection helpers

- `connect_with_screw(asm, screw, hole_anchor, drill=True, into=None, into_depth=None)`
  — seats the head on the anchor, drills the clearance hole; `into=` an
  anchor on the part underneath cuts its tap-drill hole (rail on a base).
- `connect_with_bolt_and_nut(asm, bolt, nut, hole_anchor, grip=8, head_washer=..., nut_washer=...)`
  — through-bolt; raises if the bolt is too short.
- `connect_heat_set_insert(asm, insert, face_anchor)` — insert flush in
  the face, pocket cut. Then screw into `insert.anchor("top")` with
  `drill=False`.
- `mesh_gears(asm, driver, driven, angle=0, driver_joint=None)` — `RevoluteJoint`
  at r1 + r2, tooth-in-gap. Pass the driver's own `RevoluteJoint` as
  `driver_joint` and the pair is coupled by a `GearRelation`:
  `driver_joint.set_angle(a)` turns the driven gear `-a·z1/z2` (trains animate).
- `belt_drive(asm, driver_pulley, driven_pulley, center_distance, angle=0)` —
  places the driven pulley on the driver's `belt_plane` and wraps a toothed
  `GT2Belt` (`belt.teeth`, `belt.ratio`); `gt2_center_distance(400, 20, 20)`
  gives the centre distance for a catalogue closed belt.
- `mesh_rack(asm, pinion, rack, pinion_joint)` — rack on a `SliderJoint`
  tangent to the pitch circle plus a `RackPinionRelation`:
  `pinion_joint.set_angle(a)` slides the rack `r·a`. The pinion joint's
  child anchor must be `axis` or `pitch_plane`; modules must match.
- `mount_carriage(asm, rail, carriage, at=)` — `SliderJoint`, `at` = block
  centre along the rail; raises on series mismatch or overhang.
- `tube_tee(asm, branch, main, at=)` — coped tube tee.

## Sizes and lengths

- `length` is the standard's nominal length: **under the head** for cap,
  button, pan, cheese-head screws and hex bolts; **overall** for
  countersunk, wood and set screws (they sit flush).
- `WoodScrew(gauge, length)`: gauges "4"–"12" (#8 × 32 is the workhorse);
  its interfaces carry `#8`, not `M4.2`.
- `SetScrew(size, length, point)`: `flat` / `cone` / `dog` / `cup`; too
  short for its socket + point raises.
- `HexStandoff(size, length, kind)`: `length` is the body (spacing);
  `male-female` adds a stud.
- `GearRack(module, length)` rounds down to an even tooth count (a gap at
  its `slide` origin). Gears and racks have ISO 53 root fillets (0.38 m);
  `SpurGear(..., hub_length=8)` adds a set-screw hub (`hub_end`, `set_screw`).
- `LeadScrewT8(length, lead="8")` is the printer Tr8x8: DIN 103 trapezoidal
  30°, 4 starts, **8 mm per turn** (`lead="2"`: Tr8x2 single start). Use
  `screw.lead` (not `pitch`) for a `ScrewRelation`; the nut takes the same `lead`.
- `GT2Pulley` has a 7 mm set-screw hub by default (`set_screw_0/1`, M3:
  `connect_with_screw(asm, SetScrew("M3", 4, "cup"), p.anchor("set_screw_0"), drill=False)`);
  `hub=False` for a pulley used as an idler.

## Worked examples

`cadbuildr.stdlib.examples`: `bolted_plate`, `motor_leadscrew_stack`,
`gear_pair`, `rack_and_pinion(angle)`, `rail_slide(at)`,
`pcb_on_standoffs(standoff_length)`; `build_<name>()` also returns the part
handles and joints. For wood slat construction prefer
`cadbuildr.woodworking.screwed_overlap`; for T-slot frames, `cadbuildr.tslot`.

## All part families: import paths

```python
from cadbuildr.stdlib.fasteners import (
    ButtonHeadSocketScrew, CountersunkSocketScrew, PanHeadScrew, SetScrew, WoodScrew,
    NylonLockNut, TSlotNut, DowelPin, HexStandoff,
)
from cadbuildr.stdlib.bearings import FlangedBearing, ThrustBearing, PillowBlock
from cadbuildr.stdlib.power_transmission.gears import GearRack, mesh_rack
from cadbuildr.stdlib.actuators.servos import Servo, ServoHorn
from cadbuildr.stdlib.power_transmission.pulleys import GT2Pulley, GT2Idler, GT2Belt, belt_drive, gt2_center_distance
from cadbuildr.stdlib.power_transmission.shafts.shaft_collar_part import ShaftCollar
from cadbuildr.stdlib.fasteners.retaining_rings import ExternalCirclip, InternalCirclip
from cadbuildr.stdlib.linear_motion.rollers import VWheel
from cadbuildr.stdlib.fittings import Flange, HoseBarb, PortPlug, ThreadedPortBoss
from cadbuildr.stdlib.profiles.tubes import SteelPipe
```

## Drives: `cadbuildr.stdlib.power_transmission.drives`

Use it whenever something is **driven by a belt, a chain or a coupling**.
Never draw a pulley as a cylinder, never hand-place a belt, never guess a
centre distance: the library builds the standard's tooth forms, solves the
centre distance (or tensioner) for an exact belt / chain, and checks teeth in
mesh.

```python
from cadbuildr.foundation import show
from cadbuildr.stdlib.power_transmission.drives import MotorBeltDrive

drive = MotorBeltDrive(profile="GT2-2M", motor="NEMA17", teeth_driver=20, teeth_driven=60, center_distance=120)
print(drive.report().data)       # ratio, output rpm / torque, belt teeth, teeth in mesh, wrap
print([i for i in drive.check() if i["severity"] != "info"])   # [] = good drive
show(drive)
```

### Timing belts

```python
from cadbuildr.stdlib.power_transmission.drives import SyncPulley, BeltIdler, SyncBelt, SYNC_PROFILES

SyncPulley(profile="GT2-2M", teeth=20, bore=5, belt_width=6)                 # set screws (default)
SyncPulley(profile="HTD5M", teeth=30, bore=14, belt_width=15, bore_type="keyed+set_screw")
SyncPulley(profile="T10", teeth=24, bore=20, belt_width=25, bore_type="keyed", flanges="none", hub_length=16)
BeltIdler(profile="GT2-2M", kind="smooth", outside_diameter=18, bore=5)   # back-side idler
SyncBelt(profile="GT2-2M", teeth_1=20, teeth_2=40, belt_teeth=158)       # C solved exactly
```

Profiles: `GT2-2M` (alias `GT2`), `GT2-3M`, `GT2-5M`, `HTD3M`, `HTD5M`, `HTD8M`
(aliases `3M`/`5M`/`8M`), `T2.5`, `T5`, `T10`, `MXL`, `XL`, `L`.
`bore_type`: `set_screw`, `keyed` (DIN 6885), `keyed+set_screw`, `pilot`.
`flanges`: `both`, `one`, `none`. Pulley attributes: `pitch_diameter`,
`outside_diameter`, `flange_diameter`, `band` (z of the toothed band),
`height`, `threads` (cosmetic thread data).

A belt on any path: `SyncBeltLoop(profile, wheels, belt_teeth, width)` with
`Wheel(x, y, r, side, teeth, name, driving=True)`; wheels in loop order
(counter-clockwise), `side=+1` inside the loop on the teeth, `-1` a back-side
idler (its `r` is `BeltIdler.path_radius`). Raises `BeltLengthError` when the
path is not `belt_teeth x pitch` long: move a wheel, or let
`MotorBeltDrive(tensioner=True)` place the tensioner. `belt.tooth_phase(j)`
is the angle to clock wheel `j` so a groove meets a belt tooth; `belt.mesh()`
lists wrap and teeth in mesh.

### Roller chain

```python
from cadbuildr.stdlib.power_transmission.drives import Sprocket, RollerChain, ChainDrive
Sprocket(chain_number="40", teeth=15, hub_type="B", bore=15, bore_type="keyed+set_screw")
Sprocket(chain_number="25", teeth=15, hub_type="A", bore=6, bore_type="pilot")  # plate
RollerChain(chain_number="40", teeth_1=15, teeth_2=30, links=60)  # closes exactly; .center_distance
ChainDrive(chain_number="08B", teeth_1=17, teeth_2=25, links=70, bore_1=16, bore_2=20)
```

Chains: `25`, `35`, `40`, `50`, `60` (ANSI) and `06B`, `08B`, `10B` (ISO 606).
Odd `links` -> offset link + `drives.odd_pitches` warning.

### V-belts, couplings, shafts

```python
from cadbuildr.stdlib.power_transmission.drives import VSheave, RigidCoupling, JawCoupling, BellowsCoupling, OldhamCoupling, DiscCoupling
from cadbuildr.stdlib.power_transmission.drives import KeyedShaft, ParallelKey, ClampCollar
VSheave(section="SPA", datum_diameter=160, grooves=2, bore=28)    # 34 / 38 deg by diameter
JawCoupling(size="L070", bore_a=12, bore_b=14)                     # .misalignment, .rated_torque
RigidCoupling(size="20", bore_a=5, bore_b=8, style="clamp")
KeyedShaft(diameter=20, length=120, keyseats="20,100", grooves="40,80")
ParallelKey(shaft_diameter=20, length=30); ClampCollar(bore="10", pieces="two-piece")
```

### Mating (connect, never transforms)

```python
a.ground(shaft)
a.connect(pulley.interface("axis"), shaft.interface("axis"), offset=30, angle=0.0)   # Bore on Shaft
a.connect(key.interface("bottom"), shaft.interface("keyseat_0"))                     # KeyFace on Keyseat
a.connect(belt.interface("datum"), pulley.interface("pitch_plane"))                  # BeltDatum on PitchPlane
a.connect(coupling.interface("bore_a"), motor.interface("shaft"), offset=2)
```

A GT2 belt does not mate an HTD pulley (`IncompatibleInterfaces`).

### Calculators (`cadbuildr.stdlib.power_transmission.drives.calc`)

`belt_length(d1, d2, C)`, `center_distance_for_belt(L, d1, d2)`,
`wrap_angle(d_small, d_large, C)`, `teeth_in_mesh(z, wrap_deg)`,
`sync_pitch_diameter(profile, z)`, `sprocket_pitch_diameter(p, z)`,
`chain_length_pitches(z1, z2, C, p)`, `chain_center_distance(Lp, z1, z2, p)`,
`vbelt_datum_length(d, D, C)`, `vbelt_center_distance(Ld, d, D)`,
`drive_report(z_driver, z_driven, speed_rpm=, torque_nm=, efficiency=)`.

### Checks

`check()` / `show_dag(...)["checks"]`: `drives.teeth_in_mesh` (< 6 on a
driving pulley), `drives.min_teeth` (per profile / sprocket < 9),
`drives.odd_pitches`, `drives.wrap` (chain < 120 deg), `drives.min_diameter`
(V-belt sheave), `drives.report` (info: the drive's numbers).

Errors (all `ValueError`): `UnknownSizeError`, `BoreError`,
`BeltLengthError`, `CenterDistanceError`, `DrivesError`.

## Pipes, ports and seals (fluids)

Every fluid connection is a `Port(kind, size, rating)` (on the body: +Z out
of the sealing face) or a `PortEnd` (on the fitting / plug / pipe end).
`kind` is `thread` ("G1/4"), `flange` ("EN 1092-1 DN25" + rating "PN16",
"ASME B16.5 NPS 1" + "Class 150"), `barb` (hose ID), `tube` or `weld`
(pipe OD). `connect(PortEnd, Port)` seats a fitting; `connect(Port, Port)`
bolts two flanges. Both refuse a size mismatch, EN with ASME (never
interchangeable: DN15 PCD 65 vs NPS 1/2 BC 60.5), and PN10 with PN16
above DN150. Fluid libraries put `Port` on their own inlets and outlets.

```python
from cadbuildr.stdlib.standards import flange, pipe, pipe_thread, gland, rod_groove, lip_seal_housing, mechanical_seal
flange("EN 1092-1 DN25 PN16")     # OD 115, PCD 85, 4 x M12, K 18, neck to 33.7 pipe
pipe("1", "40")                   # B36.10M: OD 33.401, wall 3.378 (OD fixed by NPS)
pipe_thread("G1/4").tap_drill     # 11.8 (G 80 %); R / Rc use the 95 % drill
gland(2.62, "dynamic_radial")     # Parker 5-2 row for THIS section: depth, width, squeeze
gland(3.53, "dynamic_radial", backups=2)   # wider groove for two back-up rings, 63 RMS
rod_groove(16, 2.62)              # rod gland: groove Ø = rod + 2 depth, AS568-114
lip_seal_housing(30, 47, 7)       # DIN 3760: bore H8, shaft h11, Ra 0.2-0.8, >= 45 HRC
mechanical_seal(20, "K")          # EN 12756: l1K 37.5 ± 1.5, rotating Ø da 37
```

- Never one squeeze for every cross-section: dynamic glands come from the
  Parker 5-2 row (1.78: 15-25 %, 2.62: 10-17 %, 3.53: 9-16 %, 5.33: 8-14 %).
- G threads seal on the face (O-ring / bonded washer); R and NPT seal on
  the thread. Threads render as plain cylinders (a foundation `Thread` in a
  boolean does not paint).
- Unknown in the sources, so the API raises instead of guessing: the DIN
  3760 size series (pass d, D, b from the seal catalogue), the ISO 3069
  seal-chamber bore (`MechanicalSeal.chamber_bore`), ISO 5597 / 3601-2
  metric housings, wiper grooves.

## Vendor catalogs: `cadbuildr.stdlib.catalogs`

Vendor parts **by part number**. Each product family is ONE parametric
`@part` taking `sku=` (the vendor part number); the SKU table gives the
family parameters, so a part number is enough. Parts carry typed interfaces
on named anchors: join them with `assembly.ground` + `assembly.connect`,
**never** position them with coordinates, and finish with `assembly.check()`
(it must return `[]`).

```python
from cadbuildr.foundation import Assembly, show
from cadbuildr.stdlib.catalogs import (
    from_sku, lookup, vendor_manifest,
    GoBildaChannel, GoBildaGridPlate, GoBildaSonicHub, GoBildaNemaMount,
)
from cadbuildr.stdlib.actuators.stepper_motors.nema_stepper_part import StepperMotor
```

### Find a part

- `from_sku("1120-0005-0144")` builds the part a vendor number stands for.
- `lookup(sku)` -> row: `.params`, `.url` (product page), `.title`, `.mass_g`.
- Prefix the vendor if two vendors share a number: `"gobilda:1309-0016-4008"`.
- Unknown numbers raise `UnknownSku`; do not invent SKUs. List what exists:
  `vendor_manifest("gobilda")["vendors"]["gobilda"]["families"]` or
  `python -m cadbuildr.stdlib.catalogs manifest gobilda`.
- **Pick by spec**: `select("peak_torque_nm>=40", mass_kg__le=1.5,
  bus="EtherCAT", sort="mass_kg")` returns rows whose published specs
  (`row.specs`, keys in `SPEC_FIELDS`) match; rows missing a spec never
  match. CLI: `python -m cadbuildr.stdlib.catalogs select "torque_nm>=10"`.
- **Vendor packages** (`pip install cadbuildr-vendor-<vendor>`, e.g.
  `cadbuildr-vendor-myactuator`) register themselves: `lookup`, `from_sku`,
  `select` and `vendor_manifest` see them with no import. Each has its own
  SKILL.md.
- A `bom_only` family has no geometry (no published dimensions):
  `cadbuildr.bom.add_bom_line(asm, **bom_for(lookup(sku)))`.

### goBILDA families

| Class | SKUs (examples) | Anchors / interfaces |
|---|---|---|
| `GoBildaChannel(sku)` | `1120-NNNN-LLLL` U-channel 48x48, `1121-…` low-side 48x12, `1143-…` mini 32x12; N holes, length `24*(N+1)` | `web_<i>` (-Z), `web_<i>_r90` (same, clocked 90 deg), `side_l_<i>` / `side_r_<i>` (1120 only), `end_a`/`end_b`; all `GoBildaPatternThru` except the ends |
| `GoBildaGridPlate(sku)` | `1116-0040-0056` (5x7 holes), `1117-…`/`1127-…` polycarbonate | `top_<ix>_<iy>`, `bottom_<ix>_<iy>` (`GoBildaPatternThru`) |
| `GoBildaSonicHub(sku)` | `1309-0016-4008` 8mm REX, `-0008` 8mm round, `-1006` 6mm D | `face` (`GoBildaPatternTapped("16")`), `bore` (`Bore(d)`) |
| `GoBildaNemaMount(sku)` | `1700-0016-0008/0011/0014/0017` (NEMA 8/11/14/17) | `mount` (`GoBildaPatternTapped("32")`), `motor` (`NemaFace(frame)`) |
| `GoBildaYellowJacket(sku)` | `5203-2402-0019` (19.2:1) ... `-0188` | `face` (`GoBildaPatternTapped("16")`), `shaft` (`Shaft(8)`), `shaft_tip` |
| `GoBildaRexShaft(sku)` | `2106-4008-0960` (96 mm), `2106-4008-<length x10>` | `axis` (`Shaft(8)`), `end_a`, `end_b` |
| `GoBildaFlangedBearing(sku)` | `1611-0514-4008` (REX), `1611-0514-0008` (round) | `flange` (`BearingFace`, into a channel `seat_web_<i>` / `seat_side_l_<i>` / `seat_side_r_<i>`), `bore` (`Bore(8)`) |
| `GoBildaSquareBeam(sku)` | `1106-0005-0040` ... `1106-0041-0328` | `top_<i>`/`bottom_<i>`/`left_<i>`/`right_<i>` (thru `"1"`), `end_a`/`end_b` (tapped `"1"`) |

Other vendors (part numbers are parsed, any valid one works):

| Class | Part numbers | Anchors / interfaces |
|---|---|---|
| `HiwinMgnRail(model_code)` | `MGNR<7/9/12/15>R<length>` | `track` (`HiwinRailTrack`, slider), `bottom` |
| `HiwinMgnBlock(model_code)` | `MGN12H`, `MGN9C`, options `Z1P M` ignored | `seat` (`HiwinBlockSeat`), `top` (`PlaneFace`) |
| `HiwinLinearGuide(model_code, travel)` | `MGN12H2R400` (2 blocks, 400 mm rail) | rail + blocks, sliders |
| `MisumiLinearShaft(part_number)` | `[E-]<SFJ/SSFJ/PSFJ/PSSFJ/PSFG><D>-<L>` | `axis` (`RodAxis`: stdlib `LinearBearing` slides), `end_a`/`end_b` (`RodEnd`) |
| `CatalogItem(part_number)` | any of the above | the part's interfaces, same names |

Channel stations: index `i` is the i-th 14 mm hole from `end_a`, 24 mm apart.
Pattern rule: a tapped face mates a thru face only if its pattern is listed
there (48 mm faces carry `"16,32"`, the 32 mm mini channel web only `"16"`);
thru-on-thru (channel on channel, plate on channel) needs one pattern in common.

### Recipes

Motor on a channel (shaft up through the first 14 mm hole):

```python
asm = Assembly()
beam = GoBildaChannel(sku="1120-0005-0144"); asm.ground(beam)
mount = GoBildaNemaMount(sku="1700-0016-0017")
asm.connect(mount.interface("mount"), beam.interface("web_0"))
motor = StepperMotor(frame=mount.nema_frame)          # stdlib, NemaBody
asm.connect(motor.interface("mount_face"), mount.interface("motor"))
```

Channel across another (a leg) and a hub on a side wall:

```python
leg = GoBildaChannel(sku="1120-0003-0096")
asm.connect(leg.interface("web_0_r90"), beam.interface("side_l_2"))
hub = GoBildaSonicHub(sku="1309-0016-4008")
asm.connect(hub.interface("face"), beam.interface("side_r_4"))
assert asm.check() == []
```

Plate under a channel: `asm.connect(plate.interface("bottom_2_2"), beam.interface("web_0"))`.

Motor + axle (cylindrical joints: `check()` reports their offsets as `info`):

```python
m = GoBildaYellowJacket(sku="5203-2402-0019")
asm.connect(m.interface("face"), beam.interface("side_l_0"))
asm.connect(GoBildaSonicHub().interface("bore"), m.interface("shaft"), offset=12)
b = GoBildaFlangedBearing(); asm.connect(b.interface("flange"), beam.interface("seat_side_l_4"))
axle = GoBildaRexShaft(sku="2106-4008-0640")
asm.connect(axle.interface("axis"), b.interface("bore"), offset=-8)
```

Linear guide: `HiwinLinearGuide(model_code="MGN12H2R400", travel=40)`, or
`asm.connect(block.interface("seat"), rail.interface("track"), offset=x)`.
Misumi shaft + stdlib bearing:
`asm.connect(LinearBearing(model="LM8UU").interface("end_a"), shaft.interface("axis"), offset=50)`.

Whole demo, every input a part number: `GoBildaMotorFrame(channel=, leg=, motor_mount=, hub=)`.

### BOM

Every catalog part has `__bom__()` (cadbuildr-bom contract): `part_number`
= SKU, `vendors=[{vendor, sku, url}]`, material/finish, mass only where the
vendor publishes it, source pages in `extra`. No prices (vendor data we do
not store). `cadbuildr.bom.build_bom(asm)` picks it up automatically.

### Vendor STEP (only when the user asks)

The parametric template is the default and is safe to share. If the user
wants the vendor's exact model: they download it from `lookup(sku).url`
themselves, then `cadbuildr.stdlib.catalogs.store_step(sku, "<file>")`, and build
with `use_vendor_step=True` (anchors/interfaces unchanged). Never commit,
upload or publish vendor STEP files; never fetch them without the user's
explicit request (`download_step(..., accept_vendor_terms=True)`).
`StepNotCached` says where to get and put the file.

### Rules

- Model only from a SKU in the table; a missing SKU is a catalog row to add
  (with its public source page), not a hand-modelled part.
- The models approximate unpublished values (wall thickness, hub length,
  mount outline, hub clamp shape, MGN groove size): each class
  docstring has an `Estimated:` list, and `Family.approximated` the same;
  check them before machining against a model.
- Do not copy vendor descriptions, images or prices into code or docs.

## Process piping components: `cadbuildr.stdlib.piping`

Standard piping parts as real hollow geometry, each end a `PipeEnd`
interface (`assembly.connect` refuses ends that do not match in size,
schedule, end type or class):

```python
from cadbuildr.stdlib.piping import Pipe, Elbow, WeldNeckFlange, FlangedJoint

pipe = Pipe("4", "40", 600)          # NPS 4 Sch 40, 600 mm, bevelled ends
elbow = Elbow("4", 90, "LR")         # ASME B16.9 long-radius elbow
flange = WeldNeckFlange("4", 150)    # ASME B16.5 class 150
joint = FlangedJoint("4", 150)       # two flanges, gasket, studs and nuts
```

To route pipe along a polyline with elbows, cut list and support-span
checks, use `cadbuildr.mep.piping.PipeRun` (the `cadbuildr-mep` library).
