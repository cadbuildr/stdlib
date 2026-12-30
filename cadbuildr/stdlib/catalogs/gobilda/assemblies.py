"""goBILDA assemblies built only by ``connect`` (no positions).

``GoBildaMotorFrame``: a 1120 U-channel (grounded), a channel leg bolted
across its side wall, a NEMA stepper mount under the web's first 14 mm hole
with a cadbuildr-stdlib ``StepperMotor`` on it (the shaft comes up through
the hole), and a Sonic Hub on the far side wall. Every input is a vendor part
number: change one and that part is swapped, the rest re-mates.

``GoBildaDriveModule``: a 1120 U-channel with a Yellow Jacket motor on one
side wall (shaft into the channel, a Sonic Hub on it) and, at the other end,
an 8 mm REX axle carried by two 1611 flanged bearings seated in the 14 mm
holes of both side walls.
"""

from __future__ import annotations

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.library import OneOf
from cadbuildr.stdlib._library import catalogs_assembly as assembly
from cadbuildr.stdlib.actuators.stepper_motors.nema_stepper_part import StepperMotor

from .motion import (
    FLANGED_BEARING_TABLE,
    REX_SHAFTS,
    YELLOW_JACKET_TABLE,
    GoBildaFlangedBearing,
    GoBildaRexShaft,
    GoBildaYellowJacket,
)
from .parts import (
    CHANNELS,
    NEMA_MOUNTS,
    SONIC_HUBS,
    GoBildaChannel,
    GoBildaNemaMount,
    GoBildaSonicHub,
)

__all__ = ["GoBildaDriveModule", "GoBildaMotorFrame"]

#: 1120 channels long enough for a motor, a leg and a hub (3+ holes).
FRAME_CHANNELS = {
    s: p for s, p in CHANNELS.items() if p["series"] == "1120" and 3 <= p["holes"] <= 17
}
LEG_CHANNELS = {s: p for s, p in CHANNELS.items() if p["holes"] <= 9}
#: Mounts whose NEMA frame cadbuildr-stdlib models as a StepperMotor.
FRAME_MOUNTS = {
    s: p for s, p in NEMA_MOUNTS.items() if p["frame"] in StepperMotor.TABLE
}


@assembly(
    category="goBILDA/Assemblies",
    name="goBILDA motor frame",
    configurations={
        "Short frame, NEMA 17": dict(
            channel="1120-0005-0144", leg="1120-0003-0096", motor_mount="1700-0016-0017"
        ),
        "Long frame, NEMA 14, low-side leg": dict(
            channel="1120-0009-0240", leg="1121-0005-0144", motor_mount="1700-0016-0014"
        ),
    },
)
class GoBildaMotorFrame(Assembly):
    """A goBILDA channel frame with a stepper on a face-tapped mount and a hub.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaMotorFrame

        GoBildaMotorFrame(
            channel="1120-0005-0144",
            leg="1120-0003-0096",
            motor_mount="1700-0016-0017",
        )

    Args:
        channel: goBILDA 1120 U-channel part number of the main beam.
        leg: part number of the channel bolted across the beam's side wall.
        motor_mount: goBILDA 1700 stepper mount part number (NEMA size follows).
        hub: goBILDA Sonic Hub part number on the far side wall.
    """

    def __init__(
        self,
        channel: OneOf[FRAME_CHANNELS] = "1120-0005-0144",
        leg: OneOf[LEG_CHANNELS] = "1120-0003-0096",
        motor_mount: OneOf[FRAME_MOUNTS] = "1700-0016-0017",
        hub: OneOf[SONIC_HUBS] = "1309-0016-4008",
    ):
        beam = GoBildaChannel(sku=channel)
        self.ground(beam)
        n = beam.holes

        mount = GoBildaNemaMount(sku=motor_mount)
        self.connect(mount.interface("mount"), beam.interface("web_0"))
        motor = StepperMotor(frame=mount.nema_frame)
        self.connect(motor.interface("mount_face"), mount.interface("motor"))

        post = GoBildaChannel(sku=leg)
        self.connect(post.interface("web_0_r90"), beam.interface(f"side_l_{n // 2}"))

        h = GoBildaSonicHub(sku=hub)
        self.connect(h.interface("face"), beam.interface(f"side_r_{n - 1}"))
        self.channel, self.leg, self.motor_mount, self.hub = (
            channel,
            leg,
            motor_mount,
            hub,
        )


#: Axles long enough to cross a 48 mm channel (bearing to bearing).
DRIVE_AXLES = {s: p for s, p in REX_SHAFTS.items() if 56 <= p["length"] <= 120}
DRIVE_CHANNELS = {
    s: p for s, p in CHANNELS.items() if p["series"] == "1120" and 2 <= p["holes"] <= 17
}


@assembly(
    category="goBILDA/Assemblies",
    name="goBILDA drive module",
    configurations={
        "Fast (5.2:1)": dict(motor="5203-2402-0005"),
        "Torque (50.9:1), long channel": dict(
            motor="5203-2402-0051", channel="1120-0009-0240"
        ),
    },
)
class GoBildaDriveModule(Assembly):
    """A channel with a Yellow Jacket motor + hub and a bearing-carried REX axle.

    Example::

        from cadbuildr.stdlib.catalogs import GoBildaDriveModule

        GoBildaDriveModule(motor="5203-2402-0005")

    Args:
        channel: goBILDA 1120 U-channel part number.
        motor: goBILDA 5203 Yellow Jacket part number (ratio follows).
        hub: Sonic Hub part number on the motor shaft (an 8 mm bore).
        axle: 8 mm REX shaft part number crossing the channel.
        bearing: 1611 flanged bearing part number (both sides).
    """

    def __init__(
        self,
        channel: OneOf[DRIVE_CHANNELS] = "1120-0005-0144",
        motor: OneOf[YELLOW_JACKET_TABLE] = "5203-2402-0019",
        hub: OneOf[SONIC_HUBS] = "1309-0016-4008",
        axle: OneOf[DRIVE_AXLES] = "2106-4008-0640",
        bearing: OneOf[FLANGED_BEARING_TABLE] = "1611-0514-4008",
    ):
        beam = GoBildaChannel(sku=channel)
        self.ground(beam)
        last = beam.holes - 1
        m = GoBildaYellowJacket(sku=motor)
        self.connect(m.interface("face"), beam.interface("side_l_0"))
        h = GoBildaSonicHub(sku=hub)
        self.connect(h.interface("bore"), m.interface("shaft"), offset=12.0)
        b_l = GoBildaFlangedBearing(sku=bearing)
        self.connect(b_l.interface("flange"), beam.interface(f"seat_side_l_{last}"))
        b_r = GoBildaFlangedBearing(sku=bearing)
        self.connect(b_r.interface("flange"), beam.interface(f"seat_side_r_{last}"))
        a = GoBildaRexShaft(sku=axle)
        overhang = (a.length - beam.width) / 2.0
        self.connect(a.interface("axis"), b_l.interface("bore"), offset=-overhang)
        self.channel, self.motor, self.hub, self.axle, self.bearing = (
            channel,
            motor,
            hub,
            axle,
            bearing,
        )
