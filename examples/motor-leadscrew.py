"""A NEMA 17 stepper, a 5-to-8 mm clamp coupling and a T8 lead screw with its brass nut."""
from cadbuildr.foundation import show
from cadbuildr.stdlib.examples.basics import motor_leadscrew_stack

show(motor_leadscrew_stack(with_thread=True))
