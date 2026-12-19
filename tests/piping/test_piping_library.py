"""Manifest, every configurable builds, eval, and (opt-in) kernel volumes."""

import os

import pytest

from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.foundation.library import discover, get_manifest
from cadbuildr.foundation.library.evaluate import evaluate

import cadbuildr.stdlib.piping as P

discover("cadbuildr.stdlib.piping")  # no entry point in a source tree

PARTS = [
    P.Pipe, P.ENPipe, P.CopperTube, P.PVCPipe, P.Elbow, P.Tee, P.Reducer, P.Cap,
    P.StubEnd, P.WeldNeckFlange, P.SlipOnFlange, P.BlindFlange, P.LapJointFlange,
    P.FlatRingGasket, P.SpiralWoundGasket, P.StudBolt, P.HeavyHexNut,
    P.SocketWeldElbow, P.SocketWeldTee, P.SocketWeldCoupling, P.ThreadedElbow,
    P.ThreadedTee, P.ThreadedCoupling, P.ThreadedUnion, P.GateValveEnvelope,
    P.GlobeValveEnvelope, P.BallValveEnvelope, P.CheckValveEnvelope,
]  # fmt: skip
ASSEMBLIES = [P.FlangedJoint]


def test_manifest_lists_every_item_without_errors():
    m = get_manifest("cadbuildr.stdlib.piping")
    assert "errors" not in m
    items = {i["cls"]: i for i in m["items"]}
    assert {c.__name__ for c in PARTS + ASSEMBLIES} == set(items)
    assert m["toolbar"]["tab"] == "Piping"
    listed = {i for s in m["toolbar"]["sections"] for i in s["items"]}
    assert listed == {i["id"] for i in m["items"]}
    for item in m["items"]:
        assert item["standard"], item["id"]  # every item cites its standard
    types = {i["type"] for i in items["WeldNeckFlange"]["interfaces"]}
    assert types == {"PipeEnd", "FlangeBoltHole"}


@pytest.mark.parametrize("cls", PARTS + ASSEMBLIES, ids=lambda c: c.__name__)
def test_every_item_builds_a_dag(cls):
    obj = cls()
    dag = show_dag(obj)
    assert dag["DAG"]
    assert [c for c in dag.get("checks", []) if c["severity"] != "info"] == []


@pytest.mark.parametrize(
    "item,inputs",
    [
        ("stdlib.piping:Pipe", {"nps": "4", "schedule": "80", "length": 600}),
        ("stdlib.piping:Elbow", {"nps": "4", "radius": "SR"}),
        ("stdlib.piping:Tee", {"nps": "6", "branch": "4"}),
        ("stdlib.piping:WeldNeckFlange", {"nps": "6", "pressure_class": 300}),
        (
            "stdlib.piping:FlangedJoint",
            {"nps": "2", "pressure_class": 600, "gasket": "spiral wound"},
        ),
        ("stdlib.piping:ThreadedElbow", {"nps": "2", "angle": 45}),
        ("stdlib.piping:GateValveEnvelope", {"nps": "6", "pressure_class": 300}),
    ],
)
def test_eval(item, inputs):
    result = evaluate({"item": item, "inputs": inputs})
    assert result["ok"], result


def test_every_part_reports_bom():
    for cls in PARTS:
        rec = cls().__bom__()
        assert rec["standard"] and rec["description"]
        if rec["mass_kg"] is not None:
            assert rec["mass_kg"] > 0


# Fields of the cadbuildr-bom contract (cadbuildr.bom.BomInfo).
BOM_FIELDS = {
    "part_number", "designation", "description", "category", "standard", "procurement",
    "material", "finish", "stock", "cut_length", "cut_width", "grain", "process",
    "process_time_h", "setup_time_h", "lead_time_days", "unit", "quantity", "mass_kg",
    "volume_mm3", "mass_source", "unit_cost", "currency", "vendors", "ref", "notes",
    "explode", "exclude", "extra",
}  # fmt: skip


def test_bom_records_use_the_bom_contract_fields():
    for cls in PARTS:
        rec = cls().__bom__()
        assert set(rec) <= BOM_FIELDS, (cls.__name__, set(rec) - BOM_FIELDS)
    pipe = P.Pipe("2", "40", 200).__bom__()
    assert pipe["procurement"] == "stock" and pipe["cut_length"] == 200


KERNEL = os.environ.get("CADBUILDR_PIPING_KERNEL")  # e.g. http://localhost:8091


@pytest.mark.skipif(
    not KERNEL, reason="set CADBUILDR_PIPING_KERNEL to a kernel-api URL"
)
@pytest.mark.parametrize(
    "make",
    [
        lambda: P.Pipe("2", "40", 200),
        lambda: P.Elbow("4", 90, "SR"),
        lambda: P.Tee("4", "2"),
        lambda: P.Reducer("6", "4", eccentric=True),
        lambda: P.Cap("4"),
        lambda: P.WeldNeckFlange("4", 150),
        lambda: P.HeavyHexNut(0.625),
    ],
)
def test_kernel_volume_matches_closed_form(make):  # pragma: no cover - needs a kernel
    import struct

    from cadbuildr.foundation import KernelApiClient

    part = make()
    dag = show_dag(part)
    for node in dag["DAG"].values():
        node["deps"].pop("library", None)
    stl = KernelApiClient(base_url=KERNEL, timeout_s=120).download_stl(
        dag=dag, mesh_config={"tolerance": 0.05, "angularTolerance": 0.05}
    )
    n = struct.unpack("<I", stl[80:84])[0]
    vol = 0.0
    for k in range(n):
        v = struct.unpack("<12f", stl[84 + 50 * k : 84 + 50 * k + 48])[3:]
        a, b, c = v[0:3], v[3:6], v[6:9]
        vol += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        ) / 6.0
    assert vol == pytest.approx(part.volume_mm3(), rel=0.002)
