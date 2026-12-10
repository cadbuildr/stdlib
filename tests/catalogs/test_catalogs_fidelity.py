"""Geometry pinned to vendor drawings, spec sheets and STEP measurements.

Measured values come from the goBILDA STEP downloads
(https://www.gobilda.com/content/step_files/<sku>.zip), read with OpenCascade
in a scratch directory; the files are never committed.
"""

import math

import pytest

from cadbuildr.stdlib.catalogs import (
    GoBildaChannel,
    GoBildaFlangedBearing,
    GoBildaNemaMount,
    GoBildaRexShaft,
    GoBildaSonicHub,
    GoBildaSquareBeam,
    GoBildaYellowJacket,
    HiwinMgnRail,
)
from cadbuildr.stdlib.catalogs.gobilda import motion, parts
from cadbuildr.stdlib.catalogs.gobilda._hub_profiles import PROFILES
from cadbuildr.stdlib.catalogs.gobilda.motion import (
    GEARBOX_LENGTH,
    MOTOR_LENGTH,
    annulus_halves,
    rex_points,
)
from cadbuildr.stdlib.catalogs.gobilda.pattern import (
    CLOCKED_R,
    channel_face,
    channel_face_patterns,
)
from cadbuildr.foundation.dag_utils import show_dag


def _area(pts):
    return 0.5 * abs(
        sum(
            pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1]
            for i in range(len(pts))
        )
    )


# --------------------------------------------------------------------------- #
# Yellow Jacket (spec sheets + 5203-2402-0019 STEP)
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "sku,overall",
    [
        ("5203-2402-0001", 107.5),
        ("5203-2402-0005", 107.5),
        ("5203-2402-0019", 116.4),  # spec sheet overall
        ("5203-2402-0051", 125.1),  # spec sheet overall
        ("5203-2402-0188", 134.0),  # spec sheet overall
    ],
)
def test_yellow_jacket_overall_length_matches_spec_sheet(sku, overall):
    m = GoBildaYellowJacket(sku=sku)
    assert m.body_length == pytest.approx(overall)
    assert show_dag(m)["DAG"]


def test_yellow_jacket_measured_section():
    assert MOTOR_LENGTH == pytest.approx(116.4 - 41.6)
    assert GEARBOX_LENGTH[2] == 41.6
    assert (motion.FACE_LENGTH, motion.FACE_FLATS) == (17.3, 32.2)
    assert motion.MOTOR_CAN_LENGTH + 18.15 == pytest.approx(MOTOR_LENGTH)
    assert (motion.MOTOR_D, motion.BAND_D, motion.ENCODER_D) == (35.6, 37.5, 36.9)


# --------------------------------------------------------------------------- #
# REX profile, shafts, bearings, beams
# --------------------------------------------------------------------------- #


def test_rex_profile_is_7_af_with_8mm_tips():
    pts = rex_points()
    radii = [math.hypot(x, y) for x, y in pts]
    assert max(radii) == pytest.approx(4.0)
    # distance of the flats from the centre: min over edge midpoints of the flats
    flats = [
        math.hypot((pts[i][0] + pts[i - 1][0]) / 2, (pts[i][1] + pts[i - 1][1]) / 2)
        for i in range(len(pts))
    ]
    assert min(flats) == pytest.approx(3.5, abs=1e-6)


def test_annulus_halves_cover_the_ring():
    a, b = annulus_halves(3.0, 4.5, steps=200)
    assert _area(a) + _area(b) == pytest.approx(
        math.pi * (4.5**2 - 3.0**2), rel=1e-3
    )


def test_rex_shaft_clip_groove():
    assert (motion.CLIP_GROOVE_D, motion.CLIP_GROOVE_AT, motion.CLIP_GROOVE_W) == (
        6.0,
        3.2,
        0.8,
    )
    # vendor page: "4mm from the short end to the far side of the clip"
    assert motion.CLIP_GROOVE_AT + motion.CLIP_GROOVE_W == pytest.approx(4.0)
    assert show_dag(GoBildaRexShaft(sku="2106-4008-0480"))["DAG"]


@pytest.mark.parametrize("sku", ["1611-0514-4008", "1611-0514-0008"])
def test_flanged_bearing_measured(sku):
    b = GoBildaFlangedBearing(sku=sku)
    assert show_dag(b)["DAG"]
    assert (motion.FLANGE_D, motion.FLANGE_T, motion.BEARING_T) == (15.0, 1.0, 5.0)
    assert (motion.INNER_RACE_OD, motion.SHIELD_OD, motion.RACE_BORE) == (
        9.85,
        12.7,
        13.1,
    )
    assert (
        motion.INNER_RACE_OD < motion.SHIELD_OD < motion.RACE_BORE < motion.BEARING_OD
    )


def test_square_beam_tap_depth():
    assert motion.BEAM_TAP_DEPTH == 10.4
    assert show_dag(GoBildaSquareBeam(sku="1106-0003-0024"))["DAG"]


# --------------------------------------------------------------------------- #
# Channels (1120 / 1121 / 1143 STEP)
# --------------------------------------------------------------------------- #


def test_1120_face_matches_the_step():
    # one 48 x 48 face of 1120-0001-0048: hole set read from the STEP
    bores, holes, slots = channel_face(48.0, [0.0], 0.0, 24 - parts.WALL)
    assert bores == [(0.0, 0.0)]
    assert len(holes) == 12  # 10 on the +-16 rows, 2 clocked across
    assert sorted(h for h in holes if abs(h[0]) < 1e-9) == [
        (0.0, -16.0), (0.0, -CLOCKED_R), (0.0, CLOCKED_R), (0.0, 16.0),
    ]  # fmt: skip
    along = sorted(
        (round(a[0], 2), round(b[0], 2)) for a, b in slots if a[1] == 0 and b[1] == 0
    )
    assert along == [(-12.69, -11.31), (11.31, 12.69)]
    diag = [sg for sg in slots if sg[0][1] != 0]
    assert len(diag) == 8
    for (u, v), (u2, v2) in diag:  # slotted 0.49 mm outward, at 45 deg
        assert abs(u2 - u) == pytest.approx(0.49)
        assert abs(v2) - abs(v) == pytest.approx(0.49)  # always outward across


def test_1143_web_matches_the_step():
    bores, holes, slots = channel_face(48.0, [0.0], 0.0, 16 - parts.WALL)
    assert holes == [] and len(slots) == 2 + 8
    assert channel_face_patterns(16 - parts.WALL) == "16"
    assert channel_face_patterns(24 - parts.WALL) == "16,16c"
    assert parts.CHANNEL_HOLE_D == {"1120": 4.0, "1121": 4.0, "1143": 4.05}


def test_long_channel_slots_join_neighbours():
    _, _, slots = channel_face(96.0, [-24.0, 0.0, 24.0], 0.0, 21.5)
    along = sorted(round(a[0], 2) for a, b in slots if a[1] == 0 and b[1] == 0)
    assert along == [-36.69, -12.69, 11.31, 35.31]


@pytest.mark.parametrize("sku", ["1120-0005-0144", "1121-0002-0072", "1143-0003-0096"])
def test_channels_build(sku):
    ch = GoBildaChannel(sku=sku)
    assert show_dag(ch)["DAG"]
    assert ch.interface("web_0").spec.patterns == (
        "16" if sku.startswith("1143") else "16,16c"
    )


def test_low_side_wall_holes():
    assert parts.LOW_SIDE_HOLE_Z == 8.0


# --------------------------------------------------------------------------- #
# Sonic Hub (1309 STEP sections)
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("sku", list(PROFILES))
def test_hub_profiles_keep_the_measured_areas(sku):
    prof = PROFILES[sku]
    assert _area(prof["outline"]) == pytest.approx(prof["areas"]["outline"], rel=0.01)
    assert _area(prof["void"]) == pytest.approx(prof["areas"]["void"], rel=0.02)
    boss = sum(_area(h) for h in prof["boss"])
    assert boss == pytest.approx(prof["areas"]["boss"], rel=0.02)
    # the outline stays inside the published 32 mm circle
    assert max(math.hypot(x, y) for x, y in prof["outline"]) <= 16.0 + 0.01
    hub = GoBildaSonicHub(sku=sku)
    assert show_dag(hub)["DAG"]
    assert {"pinch_0", "pinch_1"} <= {a.name.value for a in hub.anchors}


# --------------------------------------------------------------------------- #
# 1700 NEMA mount (1700-0016-0017 STEP)
# --------------------------------------------------------------------------- #


def test_nema17_mount_measured():
    m = GoBildaNemaMount(sku="1700-0016-0017")
    assert show_dag(m)["DAG"]
    assert (parts.MOUNT_DISC_D, parts.MOUNT_DISC_T, parts.MOUNT_ARM_W) == (
        31.95,
        2.0,
        8.0,
    )
    assert parts.MOUNT_T == 8.0
    # the NEMA 17 bolt square (31 mm) sits on the arms, rotated 45 deg
    assert 31.0 / 2 * math.sqrt(2) + 4.0 == pytest.approx(25.92, abs=0.01)
    assert m.interface("mount").spec.pattern == "16c"


# --------------------------------------------------------------------------- #
# HIWIN rail
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("size", [7, 9, 12, 15])
def test_hiwin_rail_has_grooves(size):
    rail = HiwinMgnRail(model_code=f"MGNR{size}R100")
    cuts = [
        o for o in rail.operations if getattr(getattr(o, "cut", None), "value", False)
    ]
    assert len(cuts) >= 4 + (2 if rail.holes else 0)
