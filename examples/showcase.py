"""A few stdlib parts side by side: a NEMA 17 lead-screw stack, a gantry carriage, a meshing gear pair and a 608 bearing."""
from cadbuildr.foundation import Assembly, show
from cadbuildr.stdlib.bearings.ball_bearings.deep_groove_part import DeepGrooveBearing
from cadbuildr.stdlib.examples.basics import gear_pair, motor_leadscrew_stack
from cadbuildr.stdlib.motion_kits.parts import GantryCarriage

showcase = Assembly()
for item, (x, y, z) in (
    (motor_leadscrew_stack(with_thread=False), (0, 0, 0)),
    (GantryCarriage(rod="8", spacing=60, length=90, x_rod="8", x_spacing=60, lead_screw=True), (95, 0, 0)),
    (gear_pair(), (0, -75, 0)),
    (DeepGrooveBearing(model="608"), (60, -70, 0)),
):
    item.translate([x, y, z])  # place before adding: add_component snapshots the component
    showcase.add_component(item)

show(showcase)
