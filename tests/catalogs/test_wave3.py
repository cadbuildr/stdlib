import json

import pytest

import cadbuildr.stdlib.catalogs as catalogs
from cadbuildr.stdlib.catalogs import (
    CatalogError,
    CatalogItem,
    GoBildaChannel,
    GoBildaDriveModule,
    GoBildaFlangedBearing,
    GoBildaRexShaft,
    GoBildaSonicHub,
    GoBildaSquareBeam,
    GoBildaYellowJacket,
    HiwinLinearGuide,
    HiwinMgnBlock,
    HiwinMgnRail,
    MisumiLinearShaft,
    UnknownSku,
    from_sku,
    lookup,
    vendor_manifest,
)
from cadbuildr.stdlib.catalogs.gobilda.motion import _stages
from cadbuildr.stdlib.catalogs.hiwin import MGN, parse_mgn
from cadbuildr.stdlib.catalogs.misumi import parse_linear_shaft
from cadbuildr.foundation import Assembly
from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.foundation.interfaces import IncompatibleInterfaces
from cadbuildr.foundation.library.evaluate import evaluate
from cadbuildr.foundation.library.registry import discover
from cadbuildr.foundation.math_utils import tf_relative_to_frame
from cadbuildr.stdlib.linear_motion.linear_bearings.lm_bearing_part import LinearBearing

discover(
    "cadbuildr.stdlib.catalogs"
)  # no entry point in a source tree: register by import root


def _z(part, anchor):
    t, _ = tf_relative_to_frame(part.anchor(anchor).frame, part.frame)
    return round(t[2], 6)


def _problems(asm):
    return [i for i in asm.check() if i["severity"] != "info"]


# --------------------------------------------------------------------------- #
# goBILDA: Yellow Jacket, REX shafts, flanged bearings, square beams
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "ratio,stages",
    [(1.0, 0), (3.7, 1), (5.2, 1), (13.7, 2), (19.2, 2), (26.9, 2), (50.9, 3),
     (71.2, 3), (99.5, 3), (139.0, 3), (188.0, 4)],
)  # fmt: skip
def test_planetary_stage_count(ratio, stages):
    assert _stages(ratio) == stages


@pytest.mark.parametrize("sku", list(catalogs.gobilda.motion.YELLOW_JACKETS))
def test_yellow_jackets_build(sku):
    m = GoBildaYellowJacket(sku=sku)
    assert show_dag(m)["DAG"]
    assert _z(m, "shaft_tip") == 23.5
    assert _z(m, "back") == -m.body_length
    assert m.interface("face").spec.pattern == "16"


def test_yellow_jacket_on_channel_and_hub_on_shaft():
    asm = Assembly()
    beam = GoBildaChannel(sku="1120-0003-0096")
    asm.ground(beam)
    m = GoBildaYellowJacket()
    asm.connect(m.interface("face"), beam.interface("web_1"))
    asm.connect(GoBildaSonicHub().interface("bore"), m.interface("shaft"), offset=10.0)
    assert _problems(asm) == []
    with pytest.raises(IncompatibleInterfaces):  # 6 mm D hub on the 8 mm REX shaft
        asm.connect(
            GoBildaSonicHub(sku="1309-0016-1006").interface("bore"),
            m.interface("shaft"),
        )


def test_rex_shafts_and_lengths():
    rows = catalogs.family("gobilda", "rex_shaft").skus
    assert len(rows) == 28
    for sku, row in rows.items():
        assert sku == f"2106-4008-{int(row.params['length'] * 10):04d}"
    shaft = GoBildaRexShaft(sku="2106-4008-1200")
    assert _z(shaft, "end_b") == 120.0
    assert shaft.__bom__()["mass_kg"] == pytest.approx(0.038)


@pytest.mark.parametrize("sku", ["1611-0514-4008", "1611-0514-0008"])
def test_flanged_bearing_seats_in_a_channel_hole(sku):
    asm = Assembly()
    beam = GoBildaChannel(sku="1120-0002-0072")
    asm.ground(beam)
    b = GoBildaFlangedBearing(sku=sku)
    asm.connect(b.interface("flange"), beam.interface("seat_side_r_1"))
    asm.connect(GoBildaRexShaft().interface("axis"), b.interface("bore"))
    assert _problems(asm) == []


def test_channel_bearing_seats_everywhere():
    beam = GoBildaChannel(sku="1120-0004-0120")
    names = {a.name.value for a in beam.anchors}
    for i in range(4):
        assert {f"seat_web_{i}", f"seat_side_l_{i}", f"seat_side_r_{i}"} <= names
    low = GoBildaChannel(sku="1121-0004-0120")
    assert not any(a.name.value.startswith("seat_side") for a in low.anchors)


def test_square_beam_holes_and_ends():
    beam = GoBildaSquareBeam(sku="1106-0012-0096")
    assert show_dag(beam)["DAG"]
    tops = [a for a in beam.anchors if a.name.value.startswith("top_")]
    assert len(tops) == 12
    assert beam.interface("end_a").spec.pattern == "1"


def test_square_beam_end_on_plate_and_on_beam():
    asm = Assembly()
    plate = catalogs.GoBildaGridPlate(sku="1116-0040-0056")
    asm.ground(plate)
    post = GoBildaSquareBeam(sku="1106-0005-0040")
    asm.connect(post.interface("end_a"), plate.interface("top_2_3"))
    cross = GoBildaSquareBeam(sku="1106-0005-0040")
    asm.connect(post.interface("end_b"), cross.interface("bottom_2"))
    assert _problems(asm) == []


def test_square_beam_end_does_not_fit_a_channel_station():
    asm = Assembly()
    beam = GoBildaChannel()
    asm.ground(beam)
    with pytest.raises(IncompatibleInterfaces, match="1 mm pattern"):
        asm.connect(GoBildaSquareBeam().interface("end_a"), beam.interface("web_0"))


def test_drive_module():
    d = GoBildaDriveModule()
    assert len(d.components) == 6
    assert _problems(d) == []
    result = evaluate(
        {
            "item": "stdlib.catalogs:GoBildaDriveModule",
            "inputs": {"motor": "5203-2402-0188"},
        }
    )
    assert result["ok"], result


# --------------------------------------------------------------------------- #
# Generic part-by-number item
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "number", ["1120-0005-0144", "gobilda:1309-0016-4008", "PSFJ8-150", "MGNR12R250"]
)
def test_catalog_item_builds_any_vendor(number):
    item = CatalogItem(part_number=number)
    assert show_dag(item)["DAG"]
    part = from_sku(number)
    assert {i.anchor.name.value for i in item.interfaces} == {
        i.anchor.name.value for i in part.interfaces
    }


def test_catalog_item_connects_like_the_part():
    asm = Assembly()
    beam = CatalogItem(part_number="1120-0003-0096")
    asm.ground(beam)
    asm.connect(GoBildaSonicHub().interface("face"), beam.interface("side_r_2"))
    assert _problems(asm) == []


def test_catalog_item_unknown_number():
    with pytest.raises(UnknownSku):
        CatalogItem(part_number="NOPE-1")


# --------------------------------------------------------------------------- #
# Misumi grammar
# --------------------------------------------------------------------------- #


def test_misumi_grammar():
    row = parse_linear_shaft("e-psfj 6-20")
    assert row.sku == "E-PSFJ6-20"
    assert row.params == {"type": "PSFJ", "d": 6.0, "length": 20.0, "economy": True}
    assert parse_linear_shaft("1120-0005-0144") is None
    assert lookup("PSFJ8-150").vendor == "misumi"
    shaft = from_sku("misumi:PSFJ12-300")
    assert isinstance(shaft, MisumiLinearShaft)
    assert _z(shaft, "end_b") == 300.0


@pytest.mark.parametrize(
    "bad,why",
    [("PSFJ7-100", "published diameter"), ("PSFG4-100", "PSFG"),
     ("SFJ40-100", "only as PSFJ"), ("PSFJ8-5", "outside")],
)  # fmt: skip
def test_misumi_grammar_rejects_unpublished(bad, why):
    with pytest.raises(ValueError, match=why):
        lookup(bad)


def test_misumi_shaft_takes_stdlib_linear_bearing():
    asm = Assembly()
    shaft = MisumiLinearShaft(part_number="PSFJ8-200")
    asm.ground(shaft)
    lm = LinearBearing(model="LM8UU")
    asm.connect(lm.interface("end_a"), shaft.interface("axis"), offset=50.0)
    assert _problems(asm) == []


def test_from_sku_rejects_overrides_for_parsed_numbers():
    with pytest.raises(CatalogError, match="part number alone"):
        from_sku("PSFJ8-150", length=3)


# --------------------------------------------------------------------------- #
# HIWIN MGN
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("size", sorted(MGN))
def test_mgn_table_is_consistent(size):
    g = MGN[size]
    assert g["N"] == pytest.approx((g["W"] - g["WR"]) / 2.0)
    for i in (0, 1):
        assert g["L"][i] > g["L1"][i] > g["C"][i]
    assert g["H"] > g["HR"] > g["H1"]


@pytest.mark.parametrize(
    "code,family,params",
    [
        ("MGNR12R250", "mgn_rail", {"size": 12, "length": 250.0}),
        ("MGN9H", "mgn_block", {"size": 9, "block": "H"}),
        ("MGN 12 C Z1 P M", "mgn_block", {"size": 12, "block": "C"}),
        ("MGN12CE2R1600EZ1PM", "mgn_set", {"size": 12, "block": "C", "blocks": 2,
                                           "length": 1600.0}),
    ],
)  # fmt: skip
def test_mgn_grammar(code, family, params):
    row = parse_mgn(code)
    assert row.family == family and dict(row.params) == params


def test_mgn_grammar_rejects():
    assert parse_mgn("MGN11C") is None
    with pytest.raises(ValueError, match="outside"):
        parse_mgn("MGNR12R5000")
    with pytest.raises(ValueError, match="not a HIWIN MGN rail"):
        HiwinMgnRail(model_code="MGN12H")


@pytest.mark.parametrize("size", sorted(MGN))
def test_mgn_rail_and_block_heights_match_the_table(size):
    g = MGN[size]
    rail = HiwinMgnRail(model_code=f"MGNR{size}R200")
    block = HiwinMgnBlock(model_code=f"MGN{size}H")
    assert show_dag(rail)["DAG"] and show_dag(block)["DAG"]
    assert _z(rail, "track") == g["HR"]
    # block top above the rail bottom = assembly height H
    assert _z(block, "top") + g["HR"] == pytest.approx(g["H"])
    n = int((200 - 2 * g["E"]) // g["P"]) + 1
    assert rail.holes == n


def test_mgn_set_slides_and_checks():
    guide = HiwinLinearGuide(model_code="MGN12H2R400", travel=40.0)
    assert len(guide.components) == 3
    assert _problems(guide) == []
    with pytest.raises(ValueError, match="do not fit"):
        HiwinLinearGuide(model_code="MGN15H9R100")
    with pytest.raises(IncompatibleInterfaces):
        asm = Assembly()
        rail = HiwinMgnRail(model_code="MGNR12R200")
        asm.ground(rail)
        asm.connect(
            HiwinMgnBlock(model_code="MGN9C").interface("seat"), rail.interface("track")
        )


def test_hiwin_bom():
    data = HiwinMgnBlock(model_code="MGN12H").__bom__()
    assert data["part_number"] == "MGN12H"
    assert data["vendors"][0]["vendor"] == "HIWIN"


# --------------------------------------------------------------------------- #
# Manifests
# --------------------------------------------------------------------------- #


def test_vendor_manifest_has_grammars():
    m = vendor_manifest()
    assert set(m["vendors"]) >= {"gobilda", "misumi", "hiwin"}
    for vid in ("misumi", "hiwin"):
        for fam in m["vendors"][vid]["families"].values():
            assert fam["grammar"] and fam["examples"] and fam["sources"]
            for example in fam["examples"]:
                assert lookup(f"{vid}:{example}").family == fam["id"]
    json.dumps(m)
