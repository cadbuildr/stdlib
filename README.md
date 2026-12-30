# cadbuildr-stdlib

Standard parts for CADbuildr, the Python CAD-as-code library: screws, nuts, bearings, gears, motors, linear rails, extrusions and more, to DIN/ISO sizes, as parametric parts with anchors and interfaces.

Browse and configure every part in your browser:
[cadbuildr--stdlib.cadbuildr.io](https://cadbuildr--stdlib.cadbuildr.io).

## Install

```bash
pip install cadbuildr-stdlib
```

## Example

```python
from cadbuildr.foundation import show
from cadbuildr.stdlib.fasteners import DIN912Screw
from cadbuildr.stdlib.examples import rack_and_pinion
from cadbuildr.stdlib.power_transmission.drives import MotorBeltDrive

# A stepper, two GT2 pulleys and the belt between them, placed and checked
show(MotorBeltDrive(motor="NEMA17", teeth_driver=20, teeth_driven=60, center_distance=120))

show(DIN912Screw(size="M8", length=30))
show(rack_and_pinion(angle=0.5))
```

## What's included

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

Parts are placed with joints and `assembly.connect(...)`, never by
transform math. Connection helpers: `connect_with_screw` (`into=` a tapped
hole), `connect_with_bolt_and_nut`, `connect_heat_set_insert`, `mesh_gears`,
`mesh_rack`, `belt_drive`, `mount_carriage`, `tube_tee`.

List every item with
`python -m cadbuildr.foundation.library manifest cadbuildr.stdlib`.

## Learn more

- API reference for agents: [`SKILL.md`](SKILL.md); standards data: [`STANDARDS.md`](STANDARDS.md)
- Docs: [documentation.cadbuildr.com/foundation/libraries/stdlib](https://documentation.cadbuildr.com/foundation/libraries/stdlib)
- Guides: [vendor catalogs](docs/catalogs.md) (goBILDA, HIWIN, MISUMI by part number),
  [drives](docs/drives.md) (belts, chains, couplings, whole drives)
- Worked examples in `cadbuildr.stdlib.examples`: `bolted_plate`,
  `motor_leadscrew_stack`, `gear_pair`, `rack_and_pinion`, `rail_slide`,
  `pcb_on_standoffs`
- What belongs here and what goes in a domain library:
  [`STDLIB_PROMOTION_CRITERIA.md`](STDLIB_PROMOTION_CRITERIA.md)
- Changelog: [`CHANGELOG.md`](CHANGELOG.md)

## Sources and limits

Dimensions follow the DIN/ISO/ASME standards named on each part, with the
values cited in `cadbuildr.stdlib.standards`. Values from paywalled
standards or vendor datasheets are marked Estimated in the code; the drive
simplifications are listed in [docs/drives.md](docs/drives.md#simplifications-that-remain).
