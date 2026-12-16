"""A NEMA 17 stepper motor, 40 mm body."""
from cadbuildr.foundation import show
from cadbuildr.stdlib.actuators.stepper_motors.nema_stepper_part import StepperMotor

show(StepperMotor(frame="NEMA17", body_length=40, shaft_length=24))
