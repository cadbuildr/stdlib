"""Fittings parts: build, carry their Port, and mate only the right partner."""

import pytest

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.foundation.interfaces import spec_of
from cadbuildr.stdlib.fittings import Flange, HoseBarb, PortPlug, ThreadedPortBoss
from cadbuildr.stdlib.profiles.tubes import SteelPipe
from cadbuildr.stdlib.standards import StandardsError


def _issues(asm):
    return [i for i in asm.check() if i["severity"] != "info"]


def test_flange_port_and_bolt_holes():
    f = Flange("EN 1092-1 DN50 PN16")
    port = spec_of(f.interface("face"))
    assert (port.kind, port.size, port.rating) == ("flange", "EN 1092-1 DN50", "PN16")
    assert port.clock_symmetry == 4
    assert spec_of(f.interface("bolt_0")).size == "M16"
    assert f.length == 45 and show_dag(f)["DAG"]
    asme = Flange("ASME B16.5 NPS 2 Class 150")
    assert asme.length == pytest.approx(19.1) and asme.bolt_count == 4
    assert show_dag(Flange(blind=True))["DAG"]


def test_flanges_bolt_only_to_their_own_standard():
    asm = Assembly()
    a = Flange("EN 1092-1 DN25 PN16")
    asm.ground(a)
    asm.connect(Flange("EN 1092-1 DN25 PN16").interface("face"), a.interface("face"))
    assert _issues(asm) == []
    with pytest.raises(Exception, match="never bolt"):
        asm.connect(
            Flange("ASME B16.5 NPS 1 Class 150").interface("face"), a.interface("face")
        )


def test_pipe_welds_to_flange():
    asm = Assembly()
    f = Flange("EN 1092-1 DN25 PN16")
    asm.ground(f)
    # EN pipe OD 33.7 vs NPS 1 33.401: the weld port refuses the mix
    with pytest.raises(Exception, match="sizes differ"):
        asm.connect(SteelPipe("1").interface("weld_b"), f.interface("weld_end"))
    asm2 = Assembly()
    g = Flange("ASME B16.5 NPS 1 Class 150")
    asm2.ground(g)
    asm2.connect(
        SteelPipe("1", length=200).interface("weld_b"), g.interface("weld_end")
    )
    assert _issues(asm2) == []


def test_barb_and_plug_screw_into_a_g14_boss():
    for fitting in (HoseBarb(10.0), PortPlug()):
        asm = Assembly()
        boss = ThreadedPortBoss("G1/4")
        asm.ground(boss)
        asm.connect(fitting.interface("seat"), boss.interface("port"))
        assert _issues(asm) == []
    asm = Assembly()
    boss = ThreadedPortBoss("G1/2", height=18)
    asm.ground(boss)
    with pytest.raises(Exception, match="sizes differ"):
        asm.connect(PortPlug().interface("seat"), boss.interface("port"))


def test_hose_barb_sizing():
    b = HoseBarb(13.0)
    assert b.ridge_d == pytest.approx(13 * 1.08)
    assert spec_of(b.interface("hose_end")).size == 13
    assert b.bore < 13 and b.collar_d >= 18
    assert HoseBarb(6, "G1/8", barbs=2).length < b.length


def test_port_boss_rejects_a_too_deep_port():
    with pytest.raises(StandardsError, match="floor"):
        ThreadedPortBoss("G1/4", height=8, depth=8)
