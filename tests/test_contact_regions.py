"""Threads and inserts share volume by design: ``check_interference(exact=True)``
stays silent about them and still reports what is wrong around them.

The solids are built by the local kernel (``cadbuildr-castiron``); those tests
skip without it. Screws and nuts are plain (``with_thread=False``): a modelled
thread is drawn past its major diameter, for show.
"""

import pytest

from cadbuildr.foundation import (
    Assembly,
    Circle,
    Extrusion,
    Part,
    Rectangle,
    Sketch,
    make_anchor,
)
from cadbuildr.foundation.interfaces import ScrewHole, thread_radii
from cadbuildr.stdlib.fasteners import (
    CapNut,
    CountersunkSocketScrew,
    DIN125Washer,
    DIN912Screw,
    HeatSetInsert,
    HexNut,
    HexStandoff,
    NylonInsertNut,
    WireThreadInsert,
    WoodScrew,
    connect_heat_set_insert,
    connect_with_bolt_and_nut,
    connect_with_screw,
    wire_thread_insert_hole,
)
from cadbuildr.stdlib.standards import clearance_hole, countersunk_hole, tapped_hole

DOWN = {"z_down": True}


@pytest.fixture(scope="module")
def mesher():
    pytest.importorskip("manifold3d")
    pytest.importorskip("castiron")
    from cadbuildr.foundation.interference import castiron_mesher

    return castiron_mesher()


def block(thickness, name="block", side=20):
    """Top at z=0, anchors ``top`` and ``bottom`` out of the faces."""
    p = Part()
    p.name.value = name
    p.add_operation(
        Extrusion(
            Rectangle.from_center_and_sides(Sketch(p.xy()).origin, side, side),
            -thickness,
            0,
        )
    )
    p.add_anchor(make_anchor("top", (0, 0, 0)))
    p.add_anchor(make_anchor("bottom", (0, 0, -thickness), **DOWN))
    return p


def pairs(found):
    return [i.status for i in found]


# -- declarations (no kernel) ---------------------------------------------- #


def zones(component):
    return [z for i in component.interfaces for z in i.spec.contact_zones()]


def test_nuts_screws_and_standoffs_declare_their_thread():
    for nut in (HexNut("M5"), CapNut("M5"), NylonInsertNut("M5")):
        (zone,) = zones(nut)
        assert (zone.kind, zone.side, zone.key) == ("thread", "female", 5.0)
        assert zone.z0 < -2.0
    assert zones(DIN125Washer("M5")) == []
    (zone,) = zones(DIN912Screw("M5", 16))
    assert (zone.side, zone.z0, zone.z1) == ("male", 0.0, 16.0)
    assert [z.side for z in zones(HexStandoff("M3", 10))] == ["female", "female"]
    stud = zones(HexStandoff("M3", 10, kind="male-female"))
    assert [z.side for z in stud] == ["female", "male"]


def test_inch_and_gauge_sizes_are_known():
    core, major = thread_radii("1/4-20")
    assert major == pytest.approx(3.175) and core < 5.105 / 2  # under the #7 drill
    core, major = thread_radii("#8")
    assert major == pytest.approx(2.1) and 0.8 < core < major
    assert thread_radii("#99") is None


# -- solids ---------------------------------------------------------------- #


def test_screw_through_a_plate_into_a_tapped_block(mesher):
    plate, hub = block(4, "plate"), block(20, "hub")
    clearance_hole(plate.anchor("top"), "M4", depth=4)
    tapped_hole(hub.anchor("top"), "M4", depth=10)
    asm = Assembly()
    asm.ground(plate)
    asm.add_component(hub, at=[0, 0, -4])
    asm.connect(plate.interface("top"), DIN912Screw("M4", 12, with_thread=False))
    assert pairs(asm.check_interference(exact=True, mesher=mesher, contacts=False)) == [
        "overlap"
    ]
    assert asm.check_interference(exact=True, mesher=mesher, engagement=True) == []


def test_a_screw_too_long_for_its_hole_is_reported(mesher):
    hub = block(20, "hub")
    tapped_hole(hub.anchor("top"), "M4", depth=8)
    asm = Assembly()
    asm.ground(hub)
    asm.connect(hub.interface("top"), DIN912Screw("M4", 14, with_thread=False))
    (found,) = asm.check_interference(exact=True, mesher=mesher)
    assert found.contact == "thread" and found.volume > 40.0


@pytest.mark.parametrize("nut", [HexNut, NylonInsertNut], ids=["hex", "nylon"])
def test_bolt_and_nut(mesher, nut):
    plate = block(6, "plate")
    asm = Assembly()
    asm.ground(plate)
    bolt = DIN912Screw("M5", 16, with_thread=False)
    connect_with_bolt_and_nut(
        asm, bolt, nut("M5", with_thread=False), plate.anchor("top"), grip=6
    )
    assert asm.check_interference(exact=True, mesher=mesher, engagement=True) == []


def test_a_countersunk_head_without_a_countersink_is_reported(mesher):
    for good in (True, False):
        plate = block(6, "plate")
        if good:
            countersunk_hole(plate.anchor("top"), "M4", depth=6)
        else:
            tapped_hole(plate.anchor("top"), "M4", depth=6)
        asm = Assembly()
        asm.ground(plate)
        asm.connect(
            plate.interface("top"), CountersunkSocketScrew("M4", 10, with_thread=False)
        )
        found = asm.check_interference(exact=True, mesher=mesher)
        assert pairs(found) == ([] if good else ["overlap"])


def test_standoff_screwed_from_both_ends(mesher):
    standoff = HexStandoff("M3", 12)
    asm = Assembly()
    asm.ground(standoff)
    for end, z in (("top", 14), ("bottom", -2)):
        plate = block(2, f"plate_{end}")
        clearance_hole(plate.anchor("top"), "M3", depth=2)
        asm.add_component(
            plate, at=[0, 0, z], rot_deg=[0 if end == "top" else 180, 0, 0]
        )
        asm.connect(plate.interface("top"), DIN912Screw("M3", 6, with_thread=False))
    assert asm.check_interference(exact=True, mesher=mesher, engagement=True) == []


@pytest.mark.parametrize("pocket", [True, False])
def test_heat_set_insert_in_its_pocket(mesher, pocket):
    case = block(12, "case")
    insert = HeatSetInsert("M3")
    asm = Assembly()
    asm.ground(case)
    connect_heat_set_insert(asm, insert, case.anchor("top"), pocket=pocket)
    asm.add_component(DIN912Screw("M3", 5, with_thread=False), at=[0, 0, -5])
    found = asm.check_interference(exact=True, mesher=mesher)
    # without the pocket, insert and screw both stand in solid plastic
    assert pairs(found) == ([] if pocket else ["overlap", "overlap"])


def test_wire_thread_insert_in_its_hole(mesher):
    body = block(20, "body")
    wire_thread_insert_hole(body.anchor("top"), "M6", "1.5d")
    asm = Assembly()
    asm.ground(body)
    asm.connect(body.interface("top"), WireThreadInsert("M6", "1.5d"))
    assert pairs(asm.check_interference(exact=True, mesher=mesher, contacts=False)) == [
        "overlap"
    ]
    assert asm.check_interference(exact=True, mesher=mesher) == []


@pytest.mark.parametrize("depth, faults", [(18, 0), (6, 1)])
def test_screw_drilled_into_a_second_part(mesher, depth, faults):
    slat, beam = block(10, "slat"), block(40, "beam")
    asm = Assembly()
    asm.ground(slat)
    asm.add_component(beam, at=[0, 0, -10])
    screw = DIN912Screw("M5", 25, with_thread=False)
    connect_with_screw(
        asm,
        screw,
        slat.anchor("top"),
        depth=10,
        into=beam.anchor("top"),
        into_depth=depth,
    )
    assert len(asm.check_interference(exact=True, mesher=mesher)) == faults


def test_wood_screw_in_its_pilot_hole(mesher):
    beam = block(40, "beam")
    beam.add_operation(
        Extrusion(Circle(Sketch(beam.xy()).origin, 1.4), -40, 0, cut=True)
    )
    beam.add_operation(
        Extrusion(Circle(Sketch(beam.xy()).origin, 4.4), -5, 0, cut=True)
    )
    beam.add_interface(ScrewHole("#8", 40, thread=True), "top")
    asm = Assembly()
    asm.ground(beam)
    asm.connect(beam.interface("top"), WoodScrew("8", 32))
    assert len(asm.check_interference(exact=True, mesher=mesher, contacts=False)) == 1
    assert asm.check_interference(exact=True, mesher=mesher) == []
