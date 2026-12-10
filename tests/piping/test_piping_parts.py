"""Tables against published values and geometry against hand calculations."""

import math

import pytest

from cadbuildr.stdlib.piping import (
    Cap,
    CopperTube,
    Elbow,
    ENPipe,
    NonStandardFitting,
    Pipe,
    PipingError,
    PVCPipe,
    Reducer,
    StubEnd,
    Tee,
    UnknownSchedule,
    UnknownSize,
    copper_spec,
    en_spec,
    pipe_spec,
    pvc_spec,
)
from cadbuildr.stdlib.piping import _geom as g
from cadbuildr.stdlib.piping.tables import b169
from cadbuildr.stdlib.piping.tables.b1611 import npt
from cadbuildr.stdlib.piping.tables.pipe import STEEL_PIPE
from cadbuildr.stdlib.piping.tables.sizes import canonical_nps

IN = 25.4

# --------------------------------------------------------------------------- #
# tables
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "nps,sch,od,wall",
    [
        ("1/2", "40", 21.3, 2.77),  # B36.10M Table 1
        ("2", "40", 60.3, 3.91),
        ("2", "80", 60.3, 5.54),
        ("4", "XXS", 114.3, 17.12),
        ("6", "160", 168.3, 18.26),
        ("12", "STD", 323.8, 9.53),  # STD departs from sch 40 at NPS 12
        ("12", "40", 323.8, 10.31),
        ("10", "XS", 273.0, 12.70),  # XS departs from sch 80 at NPS 10
        ("14", "10S", 355.6, 4.78),  # B36.19M 10S != B36.10M sch 10 above NPS 12
        ("14", "10", 355.6, 6.35),
        ("24", "160", 610.0, 59.54),
        ("1/8", "40", 10.3, 1.73),
    ],
)
def test_b36_walls(nps, sch, od, wall):
    s = pipe_spec(nps, sch)
    assert (s.od, s.wall) == (od, wall)


def test_size_aliases_and_errors():
    assert (
        canonical_nps("1 1/2") == canonical_nps(1.5) == canonical_nps("1½") == "1-1/2"
    )
    assert canonical_nps("DN40") == canonical_nps("NPS 1-1/2") == "1-1/2"
    with pytest.raises(UnknownSize, match="choose from"):
        pipe_spec("7")
    with pytest.raises(UnknownSchedule, match="XXS"):
        pipe_spec("14", "XXS")  # B36.10M lists no XXS above NPS 12
    with pytest.raises(UnknownSchedule):
        pipe_spec("2", "5S", "titanium")


def test_copper_pvc_en_tables():
    k = copper_spec("1", "K")  # ASTM B88: 1.125 in OD, 0.065 in wall
    assert k.od == pytest.approx(1.125 * IN) and k.wall == pytest.approx(0.065 * IN)
    assert copper_spec("3/4", "M").wall == pytest.approx(0.032 * IN, abs=1e-3)
    with pytest.raises(UnknownSchedule, match="types K, L"):
        copper_spec("1/4", "M")  # no type M at 1/4
    assert pvc_spec("2", "80").wall == 5.54  # D1785 sch 80 = B36.10M sch 80
    assert pvc_spec("12", "80").wall == pytest.approx(0.687 * IN, abs=0.01)
    e = en_spec(100, 3.6)
    assert (e.od, e.wall, e.nps) == (114.3, 3.6, "DN100")
    with pytest.raises(UnknownSchedule, match="preferred"):
        en_spec(100, 3.7)
    with pytest.raises(UnknownSchedule, match="from 1.2"):
        en_spec(100, 1.0)  # EN 10220 makes 114.3 mm from 1.2 mm wall


def test_en10220_mass_formula():
    # EN 10220 mass per metre: pi * (D - T) * T * 7.85 / 1000; 60.3 x 3.6 = 5.03 kg/m
    p = ENPipe(50, 3.6, 1000, end="PE")
    assert p.mass_kg() == pytest.approx(5.03, abs=0.01)


def test_npt_b1201_values():
    t = npt("1/2")  # ASME B1.20.1 Table 2: E0 = 0.75843 in, L2 = 0.5337 in, 14 tpi
    assert t["E0"] / IN == pytest.approx(0.75843, abs=1e-5)
    assert t["L2"] / IN == pytest.approx(0.5337, abs=1e-4)
    assert t["E1"] / IN == pytest.approx(0.77843, abs=1e-5)
    assert npt("2")["tpi"] == 11.5 and npt("4")["tpi"] == 8


def test_b169_tables_consistent():
    # a 45 elbow centre-to-end is R tan(22.5) from NPS 4 up; smaller sizes
    # carry straight tangents (B is longer), never shorter
    for nps, r in b169.ELBOW_LR90.items():
        arc = r * math.tan(math.radians(22.5))
        assert b169.ELBOW_LR45[nps] >= arc - 0.5
        if canonical_value(nps) >= 4:
            assert b169.ELBOW_LR45[nps] == pytest.approx(arc, rel=0.01)
    for nps, a in b169.ELBOW_SR90.items():
        assert a == pytest.approx(canonical_value(nps) * IN, abs=0.2)  # SR = 1 x NPS
    for (run, branch), m in b169.REDUCING_TEE_M.items():
        assert m <= b169.TEE[run] + 1e-6


def canonical_value(nps):
    from cadbuildr.stdlib.piping.tables.sizes import nps_value

    return nps_value(nps)


# --------------------------------------------------------------------------- #
# pipe geometry
# --------------------------------------------------------------------------- #


def test_pipe_volume_is_hand_computed():
    p = Pipe("2", "40", 1000, end="PE")
    od, id_ = 60.3, 60.3 - 2 * 3.91
    hand = (od**2 - id_**2) * math.pi / 4 * 1000
    assert p.volume_mm3() == pytest.approx(hand, rel=1e-9)
    assert p.plain_volume == pytest.approx(hand, rel=1e-9)
    assert p.mass_kg() == pytest.approx(
        hand * 7.85e-6, rel=1e-9
    )  # ~5.44 kg/m (B36.10M 5.44)
    assert p.mass_kg() == pytest.approx(5.44, abs=0.02)


def test_bevel_removes_the_b1625_triangle():
    p = Pipe("4", "80", 500)  # 8.56 mm wall: 37.5 deg bevel, 1.6 mm land
    s = p.spec
    t = math.tan(math.radians(37.5))
    h = (s.wall - 1.6) * t  # axial set-back of the OD
    assert p.profile[2] == pytest.approx((s.ro, h))
    # one bevel removes the triangle (land..OD) x set-back, revolved
    removed = (p.plain_volume - p.volume_mm3()) / 2
    r0, r1 = s.ri + 1.6, s.ro
    exact = 2 * math.pi * t * ((r1**3 - r0**3) / 3 - r0 * (r1**2 - r0**2) / 2)
    assert removed == pytest.approx(exact, rel=1e-9)


def test_bevel_kinds_follow_b1625():
    assert g.bevel_kind(2.11) == "square"
    assert g.bevel_kind(8.56) == "37.5"
    assert g.bevel_kind(30.96) == "compound"
    pts = g.bevel_profile(250.0, 30.96)
    assert pts[2][0] == pytest.approx(250 + 19.0)  # 37.5 deg to 19 mm, then 10 deg


def test_threaded_pipe_has_npt_taper():
    p = Pipe("1", "80", 300, end="THD")
    t = p.thread
    assert t["tpi"] == 11.5
    assert p.profile[1][0] * 2 == pytest.approx(t["major0"])  # thread major at the end
    slope = (p.profile[2][0] - p.profile[1][0]) / (p.profile[2][1] - p.profile[1][1])
    assert slope == pytest.approx(1 / 32)  # 1:16 on the diameter
    assert p.end_spec("end_a").params["end"] == "THD"


def test_other_pipe_systems_build():
    assert CopperTube("1/2", "L", 500).spec.standard == "ASTM B88"
    assert PVCPipe("2", "40", 500).volume_mm3() == pytest.approx(
        g.pipe_volume(60.3, 60.3 - 2 * 3.91, 500)
    )
    with pytest.raises(UnknownSchedule, match="schedule 80"):
        PVCPipe("2", "40", 500, end="THD")
    with pytest.raises(PipingError, match="too short"):
        Pipe("24", "160", 50)


# --------------------------------------------------------------------------- #
# B16.9 fittings
# --------------------------------------------------------------------------- #


def test_elbow_arc_length_and_ends():
    e = Elbow("2", 90, "LR")
    R = 3.00 * IN  # B16.9 LR 90 NPS 2: A = 3.00 in = R
    assert e.bend_radius == pytest.approx(R, abs=0.05)
    assert e.arc_length == pytest.approx(R * math.pi / 2)  # 119.7 mm
    assert e.arc_length == pytest.approx(119.69, abs=0.05)
    assert e.outlet == pytest.approx((R, 0, R), abs=0.05)
    s = e.spec
    torus = (s.od**2 - s.id**2) * math.pi / 4 * R * math.pi / 2
    bevels = 2 * g.bevel_removed_area(s.ri, s.wall)
    assert e.volume_mm3() == pytest.approx(torus - bevels, rel=1e-9)


def test_elbow_45_and_short_radius():
    e = Elbow("6", 45, "LR", "80")
    assert e.arc_length == pytest.approx(e.bend_radius * math.pi / 4)
    # B16.9 45 centre-to-end = tangent + R tan(22.5)
    assert e.center_to_end == pytest.approx(3.75 * IN, abs=0.05)
    sr = Elbow("4", 90, "SR")
    assert sr.bend_radius == pytest.approx(4.0 * IN, abs=0.05)
    with pytest.raises(NonStandardFitting, match="no short-radius 45"):
        Elbow("4", 45, "SR")
    with pytest.raises(NonStandardFitting, match="90 and 45"):
        Elbow("4", 60)
    with pytest.raises(UnknownSize, match="start at NPS 1"):
        Elbow("1/2", 90, "SR")
    small = Elbow("3/4", 45)  # B16.9 3/4 LR 45 = 19 mm: straight tangents
    assert small.tangent > 0 and small.centerline_length > small.arc_length


def test_tees_reducers_caps_stub():
    t = Tee("4", "2")
    assert (t.C, t.M) == (
        pytest.approx(4.12 * IN, abs=0.05),
        pytest.approx(3.50 * IN, abs=0.05),
    )
    with pytest.raises(NonStandardFitting, match="branches for"):
        Tee("4", "1")
    eq = Tee("2")
    a, ai = eq.spec.ro, eq.spec.ri
    # equal tee without bevels: run annulus + branch annulus - the part of the
    # branch inside the run (exact Steinmetz limit 16 r^3 / 3 / 2 for equal radii)
    assert g.intersecting_cylinders(a, a) == pytest.approx(8 * a**3 / 3, rel=1e-4)
    r = Reducer("4", "2")
    assert r.H == pytest.approx(4.0 * IN, abs=0.05)
    with pytest.raises(NonStandardFitting, match="small ends"):
        Reducer("4", "1/2")
    ecc = Reducer("6", "4", eccentric=True)
    assert ecc.offset == pytest.approx(ecc.spec.ro - ecc.small_spec.ro)
    assert ecc.ends["end_b"][0][1] == pytest.approx(-ecc.offset)  # flat on -Y
    c = Cap("4")
    assert c.E == pytest.approx(2.5 * IN, abs=0.05)
    assert 0 < c.volume_mm3() < g.pipe_volume(c.spec.od, 0, c.E)
    s = StubEnd("4")
    assert (s.G, s.F) == (
        pytest.approx(6.19 * IN, abs=0.05),
        pytest.approx(6.0 * IN, abs=0.05),
    )
