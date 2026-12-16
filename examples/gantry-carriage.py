"""A gantry carriage block, bored for 8 mm Y and X rods and a T8 lead-screw nut."""
from cadbuildr.foundation import show
from cadbuildr.stdlib.motion_kits.parts import GantryCarriage

show(GantryCarriage(rod="8", spacing=60, length=90, x_rod="8", x_spacing=60, lead_screw=True))
