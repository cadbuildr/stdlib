import json
from pathlib import Path

import pytest

import cadbuildr.stdlib.catalogs as catalogs
from cadbuildr.foundation.library.registry import discover
from cadbuildr.stdlib.catalogs import (
    AmbiguousSku,
    CatalogError,
    GoBildaChannel,
    GoBildaGridPlate,
    GoBildaMotorFrame,
    GoBildaNemaMount,
    GoBildaSonicHub,
    StepNotCached,
    StepPolicyError,
    UnknownSku,
    from_sku,
    lookup,
    vendor_manifest,
)
from cadbuildr.stdlib.catalogs.core import (
    Family,
    SkuRow,
    Vendor,
    register_family,
    register_vendor,
)
from cadbuildr.stdlib.catalogs.gobilda.pattern import (
    GoBildaPatternTapped,
    GoBildaPatternThru,
    grid_points,
    pattern_points,
)
from cadbuildr.foundation import Assembly
from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.foundation.interfaces import IncompatibleInterfaces
from cadbuildr.foundation.library import get_manifest
from cadbuildr.foundation.library.evaluate import evaluate
from cadbuildr.foundation.math_utils import tf_relative_to_frame
from cadbuildr.stdlib.actuators.stepper_motors.nema_stepper_part import StepperMotor

discover(
    "cadbuildr.stdlib.catalogs"
)  # no entry point in a source tree: register by import root
PKG = Path(catalogs.__file__).resolve().parent
STEP_TEXT = (
    "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION((''),'2;1');\nENDSEC;\n"
    "DATA;\nENDSEC;\nEND-ISO-10303-21;\n"
)

# BomInfo field names of the cadbuildr-bom contract (bom/contract.py).
BOM_FIELDS = {
    "part_number",
    "designation",
    "description",
    "category",
    "standard",
    "procurement",
    "material",
    "finish",
    "stock",
    "cut_length",
    "unit",
    "quantity",
    "mass_kg",
    "volume_mm3",
    "mass_source",
    "unit_cost",
    "currency",
    "vendors",
    "ref",
    "notes",
    "explode",
    "exclude",
    "extra",
}
VENDOR_REF_FIELDS = {
    "vendor",
    "sku",
    "url",
    "unit_cost",
    "currency",
    "per",
    "pack_size",
}


def _refs(dag):
    names = {v: k for k, v in dag["serializableNodes"].items()}
    nodes = dag["DAG"]
    return [
        {k: nodes[v]["params"]["value"] for k, v in n["deps"].items()}
        for n in nodes.values()
        if names[n["type"]] == "LibraryRef"
    ]


def _xyz(part, anchor):
    t, _ = tf_relative_to_frame(part.anchor(anchor).frame, part.frame)
    return [round(v, 6) for v in t]


# --------------------------------------------------------------------------- #
# Library manifest
# --------------------------------------------------------------------------- #


def test_library_manifest_lists_every_item_without_errors():
    m = get_manifest("cadbuildr.stdlib.catalogs")
    assert not m.get("errors")
    items = {i["cls"]: i for i in m["items"]}
    assert set(items) == {
        "CatalogItem",
        "GoBildaChannel",
        "GoBildaDriveModule",
        "GoBildaFlangedBearing",
        "GoBildaGridPlate",
        "GoBildaMotorFrame",
        "GoBildaNemaMount",
        "GoBildaRexShaft",
        "GoBildaSonicHub",
        "GoBildaSquareBeam",
        "GoBildaYellowJacket",
        "HiwinLinearGuide",
        "HiwinMgnBlock",
        "HiwinMgnRail",
        "MisumiLinearShaft",
    }
    assert m["toolbar"]["tab"] == "Catalogs"
    listed = {i for s in m["toolbar"]["sections"] for i in s["items"]}
    assert listed == {i["id"] for i in m["items"]}
    sku = {i["name"]: i["widget"] for i in items["GoBildaChannel"]["inputs"]}["sku"]
    assert sku["kind"] == "enum" and "1120-0049-1200" in sku["options"]
    assert {"web_0", "web_0_r90", "side_l_0", "side_r_4", "end_a"} <= set(
        items["GoBildaChannel"]["anchors"]
    )


def test_vendor_manifest_section():
    m = vendor_manifest()
    assert m["format"] == "cadbuildr.stdlib.catalogs-manifest/1"
    g = m["vendors"]["gobilda"]
    assert g["licensing"].endswith("gobilda/LICENSING.md")
    assert (PKG / "gobilda" / "LICENSING.md").is_file()
    assert set(g["families"]) == {
        "channel", "grid_plate", "sonic_hub", "nema_mount", "yellow_jacket",
        "rex_shaft", "flanged_bearing", "square_beam",
    }  # fmt: skip
    for fam in g["families"].values():
        assert fam["sources"], fam["id"]
        assert all(s.startswith("https://") for s in fam["sources"])
        assert fam["approximated"], f"{fam['id']}: say what is not published"
        for row in fam["skus"]:
            assert row["url"].startswith("https://")
            assert "price" not in json.dumps(row).lower()
    assert g["sku_count"] == 69 + 17 + 3 + 4 + 11 + 28 + 2 + 21
    json.dumps(m)  # serializable


def test_cli_lookup(capsys):
    from cadbuildr.stdlib.catalogs.__main__ import main

    assert main(["lookup", "1309-0016-4008"]) == 0
    assert json.loads(capsys.readouterr().out)["params"]["bore"] == "rex"
    assert main([]) == 2


# --------------------------------------------------------------------------- #
# SKU tables + lookup
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("series", ["1120", "1121", "1143"])
def test_channel_sku_lengths_follow_the_published_rule(series):
    rows = catalogs.family("gobilda", "channel").skus.values()
    for row in (r for r in rows if r.params["series"] == series):
        n = row.params["holes"]
        assert row.params["length"] == 24 * (n + 1)
        assert row.sku == f"{series}-{n:04d}-{24 * (n + 1):04d}"


def test_grid_plate_size_is_holes_times_grid():
    for row in catalogs.family("gobilda", "grid_plate").skus.values():
        p = row.params
        assert row.sku.endswith(f"{p['holes_x'] * 8:04d}-{p['holes_y'] * 8:04d}")


def test_lookup_and_vendor_prefix():
    row = lookup("gobilda:1700-0016-0017")
    assert row.params == {"frame": "NEMA17"} and row.mass_g == 10.0
    assert lookup(" 1700-0016-0017 ") is row
    with pytest.raises(UnknownSku, match="1120-9999-0000"):
        lookup("1120-9999-0000")
    with pytest.raises(CatalogError, match="unknown vendor"):
        lookup("nobody:1120-0005-0144")


def test_from_sku_builds_the_family_template():
    part = from_sku("1121-0003-0096")
    assert isinstance(part, GoBildaChannel)
    assert (part.length, part.height, part.holes) == (96.0, 12.0, 3)
    assert isinstance(from_sku("1116-0056-0088"), GoBildaGridPlate)


def test_ambiguous_sku_needs_vendor_prefix():
    register_vendor(Vendor("acme_test", "Acme", "https://acme.test", "test", "none"))
    fam = Family(
        vendor="acme_test",
        id="hub",
        name="Hub",
        cls=GoBildaSonicHub,
        sources=("https://acme.test/hub",),
        build=lambda row: row.sku,
    )
    fam.add(
        [
            SkuRow(
                "acme_test", "hub", "1309-0016-4008", "dup", {}, "https://acme.test/hub"
            )
        ]
    )
    register_family(fam)
    try:
        with pytest.raises(AmbiguousSku, match="<vendor>"):
            lookup("1309-0016-4008")
        assert from_sku("acme_test:1309-0016-4008") == "1309-0016-4008"
        assert lookup("gobilda:1309-0016-4008").vendor == "gobilda"
    finally:
        from cadbuildr.stdlib.catalogs import core

        core._FAMILIES.pop(("acme_test", "hub"))
        core._VENDORS.pop("acme_test")


def test_unknown_sku_input_fails_loudly():
    with pytest.raises(ValueError, match="unknown goBILDA part number"):
        GoBildaChannel(sku="1120-0000-0000")


# --------------------------------------------------------------------------- #
# Geometry + anchors
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "sku", ["1120-0001-0048", "1120-0049-1200", "1121-0005-0144", "1143-0017-0432"]
)
def test_channels_build(sku):
    part = GoBildaChannel(sku=sku)
    assert show_dag(part)["DAG"]
    n = part.holes
    xs = [_xyz(part, f"web_{i}")[0] for i in range(n)]
    assert xs[0] == pytest.approx(-part.length / 2 + 24)
    assert all(b - a == pytest.approx(24) for a, b in zip(xs, xs[1:]))
    sides = [a.name.value for a in part.anchors if a.name.value.startswith("side_")]
    assert len(sides) == (2 * n if part.height == 48 else 0)


def test_channel_patterns_per_width():
    wide = GoBildaChannel(sku="1120-0003-0096")
    mini = GoBildaChannel(sku="1143-0003-0096")
    assert wide.interface("web_0").spec.patterns == "16,16c"
    assert wide.interface("side_l_1").spec.patterns == "16,16c"
    assert mini.interface("web_0").spec.patterns == "16"


@pytest.mark.parametrize("sku", ["1116-0024-0040", "1116-0232-0424", "1127-0040-0352"])
def test_grid_plates_build(sku):
    plate = GoBildaGridPlate(sku=sku)
    assert show_dag(plate)["DAG"]
    assert plate.interfaces, "every plate has at least one pattern centre"


@pytest.mark.parametrize("sku", list(catalogs.gobilda.parts.SONIC_HUBS))
def test_hubs_build(sku):
    hub = GoBildaSonicHub(sku=sku)
    assert show_dag(hub)["DAG"]
    assert hub.interface("bore").spec.d == hub.bore_d


@pytest.mark.parametrize("sku", list(catalogs.gobilda.parts.NEMA_MOUNTS))
def test_nema_mounts_build_and_clear_the_pilot(sku):
    mount = GoBildaNemaMount(sku=sku)
    assert show_dag(mount)["DAG"]
    d = mount.NEMA[mount.nema_frame]
    # the threaded 32 mm pattern clears the pilot and the motor screw holes
    for x, y in pattern_points(["32"]):
        r = (x * x + y * y) ** 0.5
        assert r - 1.65 > d["pilot"] / 2 + 0.5
        for sx in (-1, 1):
            for sy in (-1, 1):
                gap = (
                    (x - sx * d["pitch"] / 2) ** 2 + (y - sy * d["pitch"] / 2) ** 2
                ) ** 0.5
                assert gap > 1.65 + d["screw_d"] / 2


def test_grid_points_skip_bore_and_clocked_neighbours():
    pts = grid_points([-8.0, 0.0, 8.0], [-8.0, 0.0, 8.0], [(0.0, 0.0)])
    assert sorted(pts) == [(-8.0, -8.0), (-8.0, 8.0), (8.0, -8.0), (8.0, 8.0)]


# --------------------------------------------------------------------------- #
# Interfaces + connect
# --------------------------------------------------------------------------- #


def test_motor_frame_connects_and_checks_ok():
    frame = GoBildaMotorFrame()
    assert len(frame.components) == 5
    assert frame.check() == []
    assert show_dag(frame)["DAG"]


@pytest.mark.parametrize(
    "inputs",
    [
        {"channel": "1120-0017-0432", "leg": "1143-0009-0240"},
        {"motor_mount": "1700-0016-0014", "hub": "1309-0016-1006"},
    ],
)
def test_motor_frame_sku_inputs_swap_parts(inputs):
    frame = GoBildaMotorFrame(**inputs)
    assert frame.check() == []
    used = {json.loads(r["inputs"]).get("sku") for r in _refs(show_dag(frame))}
    assert set(inputs.values()) <= used
    result = evaluate({"item": "stdlib.catalogs:GoBildaMotorFrame", "inputs": inputs})
    assert result["ok"], result


def test_tapped_pattern_must_exist_on_the_face():
    asm = Assembly()
    mini = GoBildaChannel(sku="1143-0003-0096")  # web has the 16 mm pattern only
    asm.ground(mini)
    mount = GoBildaNemaMount(sku="1700-0016-0017")  # clocked 16 mm pattern
    with pytest.raises(IncompatibleInterfaces, match="16c mm pattern"):
        asm.connect(mount.interface("mount"), mini.interface("web_0"))


def test_hub_on_mini_channel_and_plate_on_channel():
    asm = Assembly()
    beam = GoBildaChannel(sku="1143-0003-0096")
    asm.ground(beam)
    asm.connect(GoBildaSonicHub().interface("face"), beam.interface("web_1"))
    plate = GoBildaGridPlate(sku="1116-0040-0040")
    asm.connect(plate.interface("bottom_2_2"), beam.interface("web_0"))
    assert asm.check() == []


def test_stepper_on_mount_needs_the_same_frame():
    asm = Assembly()
    mount = GoBildaNemaMount(sku="1700-0016-0014")
    asm.ground(mount)
    with pytest.raises(IncompatibleInterfaces, match="frame"):
        asm.connect(
            StepperMotor(frame="NEMA17").interface("mount_face"),
            mount.interface("motor"),
        )


def test_interface_types_are_namespaced():
    from cadbuildr.foundation.interfaces import find_rule

    assert find_rule("GoBildaPatternTapped", "GoBildaPatternThru")
    assert find_rule("GoBildaPatternThru", "GoBildaPatternThru")
    assert GoBildaPatternTapped.ROLE == "male" and GoBildaPatternThru.ROLE == "female"


# --------------------------------------------------------------------------- #
# BOM contract
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "part", [GoBildaChannel, GoBildaGridPlate, GoBildaSonicHub, GoBildaNemaMount]
)
def test_bom_matches_the_bom_contract(part):
    inst = part()
    data = inst.__bom__()
    assert set(data) <= BOM_FIELDS
    assert data["part_number"] == inst.sku and data["procurement"] == "buy"
    (ref,) = data["vendors"]
    assert set(ref) <= VENDOR_REF_FIELDS
    assert ref["vendor"] == "goBILDA" and ref["url"].startswith("https://")
    assert "unit_cost" not in data and "unit_cost" not in ref  # no vendor prices
    assert data["extra"]["license"].endswith("LICENSING.md")


def test_bom_mass_only_where_published():
    assert GoBildaSonicHub().__bom__()["mass_kg"] == pytest.approx(0.014)
    assert "mass_kg" not in GoBildaChannel(sku="1120-0005-0144").__bom__()
    assert (
        GoBildaGridPlate(sku="1117-0040-0352").__bom__()["material"] == "polycarbonate"
    )


def test_decorator_bom_template():
    item = GoBildaChannel.__library_item__
    assert item.extra["bom"] == {"part_number": "{sku}"}


# --------------------------------------------------------------------------- #
# Vendor STEP: user cache only
# --------------------------------------------------------------------------- #


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv("CADBUILDR_CATALOGS_CACHE", str(tmp_path / "cache"))
    return tmp_path / "cache"


def test_vendor_step_not_cached_says_where_to_get_it(cache):
    with pytest.raises(StepNotCached, match="store_step"):
        GoBildaSonicHub(use_vendor_step=True)


def test_store_step_then_build_from_it(cache, tmp_path):
    src = tmp_path / "downloaded.step"
    src.write_text(STEP_TEXT)
    path = catalogs.store_step("1309-0016-4008", src)
    assert path == cache / "gobilda" / "1309-0016-4008.step" and path.is_file()
    hub = GoBildaSonicHub(sku="1309-0016-4008", use_vendor_step=True)
    names = [type(op).__name__ for op in hub.operations]
    assert names == ["ImportStep"]
    # anchors and interfaces are the template's
    assert hub.interface("face") and hub.interface("bore")


def test_store_step_rejects_non_step(cache, tmp_path):
    bad = tmp_path / "x.step"
    bad.write_text("not a step file")
    with pytest.raises(ValueError, match="not a STEP file"):
        catalogs.store_step("1309-0016-4008", bad)


def test_download_needs_explicit_terms_and_https(cache):
    with pytest.raises(StepPolicyError, match="accept_vendor_terms"):
        catalogs.download_step("1309-0016-4008", "https://example.com/x.step")
    with pytest.raises(StepPolicyError, match="https"):
        catalogs.download_step(
            "1309-0016-4008", "http://example.com/x.step", accept_vendor_terms=True
        )


def test_cache_paths_are_safe(cache):
    with pytest.raises(CatalogError, match="safe"):
        catalogs.cached_step_path("gobilda", "../../etc/passwd")


def test_no_vendor_cad_files_in_the_package():
    root = PKG.parent.parent
    offenders = [
        p
        for p in root.rglob("*")
        if p.suffix.lower() in {".step", ".stp", ".stl", ".iges", ".igs", ".sldprt"}
    ]
    assert offenders == [], "never commit vendor CAD files"


def test_an_absent_vendor_names_the_package_to_add():
    with pytest.raises(CatalogError, match="'cadbuildr-vendor-no-such-maker'"):
        catalogs.vendor("no_such_maker")


def test_a_misspelt_vendor_gets_the_right_one():
    known = catalogs.vendors()[0].id
    with pytest.raises(CatalogError, match=f"Did you mean '{known}'"):
        catalogs.vendor(known + "x")


def test_a_vendor_that_fails_to_load_says_why(monkeypatch):
    from cadbuildr.stdlib.catalogs import core

    monkeypatch.setitem(core._PACKAGE_ERRORS, "brokenmaker", "ImportError: no paint")
    with pytest.raises(CatalogError, match="failed to load: ImportError: no paint"):
        core.vendor("brokenmaker")
