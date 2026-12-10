"""cadbuildr.stdlib.piping: standard process-piping components as real hollow geometry.

* Pipe and tube (:mod:`.pipe`): ASME B36.10M / B36.19M steel (NPS 1/8-24,
  5S-XXS), EN 10220 / ISO 4200 tube, ASTM B88 copper (K/L/M), ASTM D1785 PVC;
  bevelled (ASME B16.25), plain or NPT (ASME B1.20.1) ends.
* ASME B16.9 butt-weld fittings (:mod:`.fittings_bw`): LR/SR elbows, tees,
  concentric / eccentric reducers, caps, stub ends.
* ASME B16.5 flanges, B16.20 / B16.21 gaskets, studs and B18.2.2 heavy hex
  nuts, ``bolt_up`` and ``FlangedJoint`` (:mod:`.flanges`).
* ASME B16.11 class 3000 forged fittings and MSS SP-83 unions (:mod:`.forged`).
* ASME B16.10 valve envelopes with real flanged ends (:mod:`.valves`).

Every end carries a ``PipeEnd`` interface (:mod:`.interfaces`) and
``assembly.connect`` refuses ends that do not join (size, schedule, end
type, class).

Routing these into a piping system (``PipeRun``, ``route``) and the demo
systems live in ``cadbuildr.mep.piping``.
"""

LIBRARY_ID = "stdlib.piping"
LIBRARY_NAME = "Piping"
LIBRARY_TAB = "Piping"

TOOLBAR = {
    "tab": LIBRARY_TAB,
    "sections": [
        {"id": "pipe", "label": "Pipe", "items": ["Pipe", "ENPipe", "CopperTube", "PVCPipe"]},
        {
            "id": "butt-weld",
            "label": "Butt-weld fittings",
            "items": ["Elbow", "Tee", "Reducer", "Cap", "StubEnd"],
        },
        {
            "id": "flanges",
            "label": "Flanges and bolting",
            "items": [
                "WeldNeckFlange", "SlipOnFlange", "BlindFlange", "LapJointFlange",
                "FlatRingGasket", "SpiralWoundGasket", "StudBolt", "HeavyHexNut", "FlangedJoint",
            ],
        },
        {
            "id": "forged",
            "label": "Forged fittings",
            "items": [
                "SocketWeldElbow", "SocketWeldTee", "SocketWeldCoupling",
                "ThreadedElbow", "ThreadedTee", "ThreadedCoupling", "ThreadedUnion",
            ],
        },
        {
            "id": "valves",
            "label": "Valves",
            "items": ["GateValveEnvelope", "GlobeValveEnvelope", "BallValveEnvelope", "CheckValveEnvelope"],
        },
    ],
}  # fmt: skip

from . import interfaces  # noqa: E402,F401  (registers the mate rules)
from .errors import (  # noqa: E402
    EndMismatch,
    NonStandardAngle,
    NonStandardFitting,
    PipingError,
    RoutingError,
    UnknownSchedule,
    UnknownSize,
)
from .fittings_bw import Cap, Elbow, Reducer, StubEnd, Tee  # noqa: E402
from .flanges import (  # noqa: E402
    BlindFlange,
    FlangedJoint,
    FlatRingGasket,
    HeavyHexNut,
    LapJointFlange,
    SlipOnFlange,
    SpiralWoundGasket,
    StudBolt,
    WeldNeckFlange,
    bolt_up,
)
from .forged import (  # noqa: E402
    SocketWeldCoupling,
    SocketWeldElbow,
    SocketWeldTee,
    ThreadedCoupling,
    ThreadedElbow,
    ThreadedTee,
    ThreadedUnion,
)
from .interfaces import (  # noqa: E402
    FlangeBoltHole,
    LapBacking,
    LapSeat,
    NutFace,
    PipeEnd,
    StudSeat,
    check_ends,
    end_mismatch,
)
from .pipe import CopperTube, ENPipe, Pipe, PVCPipe  # noqa: E402
from .spec import PipeSpec, copper_spec, en_spec, pipe_spec, pvc_spec  # noqa: E402
from .valves import (  # noqa: E402
    BallValveEnvelope,
    CheckValveEnvelope,
    GateValveEnvelope,
    GlobeValveEnvelope,
)

__all__ = [
    "LIBRARY_ID",
    "BallValveEnvelope",
    "BlindFlange",
    "Cap",
    "CheckValveEnvelope",
    "CopperTube",
    "ENPipe",
    "Elbow",
    "EndMismatch",
    "FlangeBoltHole",
    "FlangedJoint",
    "FlatRingGasket",
    "GateValveEnvelope",
    "GlobeValveEnvelope",
    "HeavyHexNut",
    "LapBacking",
    "LapJointFlange",
    "LapSeat",
    "NonStandardAngle",
    "NonStandardFitting",
    "NutFace",
    "PVCPipe",
    "Pipe",
    "PipeEnd",
    "PipeSpec",
    "PipingError",
    "Reducer",
    "RoutingError",
    "SlipOnFlange",
    "SocketWeldCoupling",
    "SocketWeldElbow",
    "SocketWeldTee",
    "SpiralWoundGasket",
    "StubEnd",
    "StudBolt",
    "StudSeat",
    "Tee",
    "ThreadedCoupling",
    "ThreadedElbow",
    "ThreadedTee",
    "ThreadedUnion",
    "UnknownSchedule",
    "UnknownSize",
    "WeldNeckFlange",
    "bolt_up",
    "check_ends",
    "copper_spec",
    "en_spec",
    "end_mismatch",
    "pipe_spec",
    "pvc_spec",
]
