"""Flanges, pipe schedules, BSP tap drills and seals against their cited sources."""

import pytest

from cadbuildr.stdlib.standards import (
    FlangeMismatch,
    StandardsError,
    UnknownSealDimension,
    UnknownSize,
    en_pipe_od,
    flange,
    flange_designations,
    gland,
    lip_seal_housing,
    mechanical_seal,
    pipe,
    pipe_thread,
    rod_groove,
)
from cadbuildr.stdlib.standards.flanges import check_mating
from cadbuildr.stdlib.standards.seals import PARKER_5_2, dynamic_gland_row


# --- flanges [S77][S78][S79] -------------------------------------------------
def test_en1092_pn16_rows():
    f = flange("EN 1092-1 DN25 PN16")
    assert (f.od, f.pcd, f.bolts, f.bolt, f.hole, f.thickness) == (
        115,
        85,
        4,
        "M12",
        14,
        18,
    )
    assert f.pipe_od == 33.7 and f.rf_d == 68 and f.length == 40
    assert f.bore == pytest.approx(33.7 - 2 * 2.6)
    assert flange("DN65").bolts == 8  # [S77] gives 8, some older tables 4
    big = flange("DN300 PN16")
    assert (big.od, big.pcd, big.bolts, big.bolt, big.hole) == (460, 410, 12, "M24", 26)


def test_pn10_equals_pn16_to_dn150_then_differs():
    for dn in (15, 50, 150):
        a, b = flange(f"DN{dn} PN10"), flange(f"DN{dn} PN16")
        assert (a.od, a.pcd, a.bolts, a.bolt) == (b.od, b.pcd, b.bolts, b.bolt)
        check_mating(a, b)
    assert flange("DN200 PN10").bolts == 8 and flange("DN200 PN16").bolts == 12
    p10 = flange("DN250 PN10")
    assert (p10.od, p10.pcd, p10.bolts, p10.bolt) == (395, 350, 12, "M20")
    assert (flange("DN300 PN10").od, flange("DN300 PN10").pcd) == (445, 400)
    with pytest.raises(FlangeMismatch):
        check_mating("DN200 PN10", "DN200 PN16")


def test_asme_class150_rows_and_no_mixing():
    f = flange("ASME B16.5 NPS 1/2 Class 150")
    assert (f.od, f.pcd, f.bolts, f.bolt, f.hole) == (89.0, 60.5, 4, '1/2"', 15.7)
    assert f.thickness + f.rf_h == pytest.approx(11.2)  # RF included [S79]
    assert f.pipe_od == pytest.approx(0.840 * 25.4)
    assert flange("NPS 4").bolts == 8
    with pytest.raises(FlangeMismatch, match="never bolt"):
        check_mating("EN 1092-1 DN15 PN16", "ASME B16.5 NPS 1/2 Class 150")


def test_flange_unknowns_name_the_choices():
    with pytest.raises(UnknownSize, match="DN"):
        flange("DN350 PN16")
    with pytest.raises(UnknownSize, match="150"):
        flange("NPS 1 Class 300")
    with pytest.raises(UnknownSize):
        flange("PN16 25")
    names = flange_designations()
    assert "EN 1092-1 DN200 PN10" in names and "EN 1092-1 DN25 PN10" not in names


# --- pipe [S74][S75][S76][S77] -------------------------------------------------
def test_b36_10m_schedules():
    p = pipe("1", "40")
    assert (p.od, p.wall) == (pytest.approx(33.401), pytest.approx(3.378))
    assert pipe("NPS 1", "80").wall == pytest.approx(0.179 * 25.4, abs=1e-3)
    assert pipe("2", "STD").wall == pipe("2", "40").wall
    assert pipe("12", "40").od == pytest.approx(323.85)
    with pytest.raises(StandardsError):
        pipe("12", "STD")  # STD = 40 only to NPS 10 [S76]
    with pytest.raises(StandardsError):
        pipe("1", "160")
    with pytest.raises(UnknownSize):
        pipe("5")


def test_en_pipe_od():
    assert en_pipe_od(25) == 33.7 and en_pipe_od("DN150") == 168.3
    with pytest.raises(UnknownSize):
        en_pipe_od(30)


# --- BSP tap drills [S80], map §7.3 #11 --------------------------------------
@pytest.mark.parametrize(
    "size,g,r",
    [("3/8", 15.3, 15.0), ("1/2", 19.1, 18.7), ("1", 30.9, 30.4), ("2", 57.2, 56.8)],
)
def test_bsp_tap_drills_follow_s80(size, g, r):
    assert pipe_thread(f"G{size}").tap_drill == g
    assert pipe_thread(f"R{size}").tap_drill == r


# --- dynamic glands [S70], map §7.3 #9 ----------------------------------------
@pytest.mark.parametrize(
    "cs,lo,hi",
    [(1.78, 0.15, 0.25), (2.62, 0.10, 0.17), (3.53, 0.09, 0.16), (5.33, 0.08, 0.14)],
)
def test_dynamic_gland_squeeze_per_cross_section(cs, lo, hi):
    g = gland(cs, "dynamic_radial")
    assert lo <= g.squeeze <= hi
    row = dynamic_gland_row(cs)
    assert row.depth[0] <= g.depth <= row.depth[1]
    assert row.widths[0][0] <= g.width <= row.widths[0][1]
    assert g.finish_rms == 32


def test_dynamic_gland_old_single_band_is_gone():
    # the 15 % default exceeded the 5.33 maximum (14 %); 10 % is below the 1.78 minimum
    with pytest.raises(StandardsError, match="5-2"):
        gland(5.33, "dynamic_radial", squeeze=0.15)
    with pytest.raises(StandardsError, match="5-2"):
        gland(1.78, "dynamic_radial", squeeze=0.10)
    assert gland(1.78, "dynamic_radial").depth == pytest.approx(0.056 * 25.4, abs=1e-3)
    with pytest.raises(UnknownSize, match="Parker 5-2"):
        gland(2.0, "dynamic_radial")


def test_backup_widths_and_finish():
    g0, g1, g2 = (gland(3.53, "dynamic_radial", backups=n) for n in (0, 1, 2))
    assert g0.width < g1.width < g2.width
    assert g2.width == pytest.approx((0.275 + 0.280) / 2 * 25.4, abs=1e-3)
    assert (g1.finish_rms, g2.finish_rms) == (63, 63)
    with pytest.raises(StandardsError):
        gland(3.53, "static_radial", backups=1)
    assert len(PARKER_5_2) == 5


def test_rod_groove():
    r = rod_groove(16, 2.62)
    assert r.groove_d == pytest.approx(16 + 2 * r.gland.depth)
    assert r.ring.name == "AS568-114" and 0 <= r.stretch <= 0.05
    with pytest.raises(StandardsError, match="No AS568"):
        rod_groove(12, 2.62)


# --- lip and mechanical seals [S61][S65][S66][S67] ----------------------------
def test_lip_seal_housing_h8_h11():
    h = lip_seal_housing(30, 47, 7)
    assert (h.bore_min, h.bore_max) == (47.0, pytest.approx(47.039))
    assert (h.shaft_min, h.shaft_max) == (pytest.approx(29.87), 30.0)
    assert h.shaft_ra == (0.2, 0.8) and h.shaft_hrc_min == 45
    with pytest.raises(StandardsError):
        lip_seal_housing(47, 30, 7)


def test_en12756_envelope():
    k, n = mechanical_seal(20, "K"), mechanical_seal(20, "N")
    assert (k.length, n.length, k.axial_tol) == (37.5, 45, 1.5)
    assert mechanical_seal(10).axial_tol == 0.5 and mechanical_seal(50).length == 47.5
    with pytest.raises(UnknownSealDimension):
        k.chamber_bore
    with pytest.raises(UnknownSize):
        mechanical_seal(6)
