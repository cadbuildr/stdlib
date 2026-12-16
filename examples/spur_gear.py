"""A module 1, 20-tooth spur gear on a 5 mm bore."""
from cadbuildr.foundation import show
from cadbuildr.stdlib.power_transmission.gears.spur_gear_part import SpurGear

show(SpurGear(module=1, teeth=20, face_width=6, bore=5, hub_length=0))
