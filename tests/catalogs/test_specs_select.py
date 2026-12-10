"""Typed specs, select(), BOM-only families and vendor-package entry points."""

import pytest

from cadbuildr.stdlib.catalogs import (
    SPEC_FIELDS,
    CatalogError,
    bom_for,
    from_sku,
    lookup,
    select,
    vendor_manifest,
)
from cadbuildr.stdlib.catalogs import core
from cadbuildr.stdlib.catalogs.core import (
    Family,
    SkuRow,
    Vendor,
    register_family,
    register_vendor,
)

V = "zz-test-actuators"


def _row(sku, **specs):
    return SkuRow(
        vendor=V,
        family="act",
        sku=sku,
        title=sku,
        params={},
        url="https://example.com/" + sku,
        specs=specs,
        datasheet=f"https://example.com/{sku}.pdf",
    )


@pytest.fixture(scope="module", autouse=True)
def fake_vendor():
    register_vendor(Vendor(id=V, name="ZZ", homepage="https://example.com",
                           data_policy="test", licensing="none",
                           package="zz-test", catalog_version="1.2.3"))  # fmt: skip
    fam = Family(vendor=V, id="act", name="Test actuators", cls=None, bom_only=True,
                 sources=("https://example.com",), last_verified="2026-12-09")  # fmt: skip
    fam.add([
        _row("ZZ-A", rated_torque_nm=10, peak_torque_nm=30, mass_kg=0.5,
             bus=["CAN"], gear_type="planetary", brake=False),
        _row("ZZ-B", rated_torque_nm=40, peak_torque_nm=90, mass_kg=1.2,
             bus=["CAN", "EtherCAT"], gear_type="harmonic", brake=True),
        _row("ZZ-C", rated_torque_nm=60, mass_kg=2.0),
    ])  # fmt: skip
    register_family(fam)
    yield
    core._FAMILIES.pop((V, "act"), None)
    core._VENDORS.pop(V, None)


def skus(rows):
    return [r.sku for r in rows]


def test_specs_are_typed_and_validated():
    row = lookup("ZZ-B")
    assert row.specs["bus"] == ("CAN", "EtherCAT")
    assert row.mass_g == 1200.0 and row.spec("torque_nm") == 40.0
    with pytest.raises(CatalogError, match="unknown spec"):
        _row("bad", torque=3)
    with pytest.raises(CatalogError, match="number"):
        _row("bad", rated_torque_nm="lots")
    with pytest.raises(CatalogError, match="bool"):
        _row("bad", brake="yes")
    with pytest.raises(CatalogError, match="canonical"):
        _row("bad", bus=["CAN BUS"])  # vendor wording: map it to "CAN"
    with pytest.raises(CatalogError, match="canonical"):
        _row("bad", gear_type="Harmonic Drive")
    assert {
        "rated_torque_nm",
        "peak_torque_nm",
        "gear_ratio",
        "bus",
        "encoder_bits",
    } <= set(SPEC_FIELDS)


def test_select_strings_keywords_sort_and_missing_specs():
    assert skus(select("peak_torque_nm>=40", vendor=V)) == ["ZZ-B"]  # ZZ-C has no peak
    assert skus(select(torque_nm__ge=40, mass_kg__le=1.5, vendor=V)) == ["ZZ-B"]
    assert skus(select(bus="ethercat", vendor=V)) == [
        "ZZ-B"
    ]  # list membership, any case
    assert skus(select(gear_type="Harmonic", vendor=V)) == ["ZZ-B"]
    assert skus(select(brake=False, vendor=V)) == ["ZZ-A"]
    assert skus(select(vendor=V, sort="-mass_kg")) == ["ZZ-C", "ZZ-B", "ZZ-A"]
    with pytest.raises(CatalogError):
        select("torque is big")
    with pytest.raises(CatalogError):
        select(mass_kg__about=1)
    with pytest.raises(CatalogError):
        select(vendor=V, sort="colour")


def test_bom_only_family_and_bom_traceability():
    with pytest.raises(CatalogError, match="add_bom_line"):
        from_sku("ZZ-A")
    info = bom_for(lookup("ZZ-B"))
    assert info["part_number"] == "ZZ-B" and info["mass_kg"] == pytest.approx(1.2)
    extra = info["extra"]
    assert extra["catalog_package"] == "zz-test" and extra["catalog_version"] == "1.2.3"
    assert extra["last_verified"] == "2026-12-09"
    assert extra["datasheet"] == "https://example.com/ZZ-B.pdf"
    assert extra["specs"]["bus"] == ["CAN", "EtherCAT"]


def test_family_validation():
    with pytest.raises(CatalogError, match="bom_only"):
        Family(vendor=V, id="x", name="x", cls=None, sources=())
    with pytest.raises(CatalogError, match="ISO date"):
        Family(
            vendor=V,
            id="x",
            name="x",
            cls=None,
            bom_only=True,
            sources=(),
            last_verified="Dec 9",
        )


def test_manifest_shows_specs_and_bom_only():
    m = vendor_manifest(V)["vendors"][V]
    fam = m["families"]["act"]
    assert fam["bom_only"] is True and fam["item"] is None
    assert fam["last_verified"] == "2026-12-09"
    assert fam["skus"][0]["specs"]["rated_torque_nm"] == 10.0
    assert m["package"] == "zz-test"


def test_broken_vendor_package_is_reported_not_fatal(monkeypatch):
    class EP:
        name = "broken"

        def load(self):
            raise ImportError("boom")

    import importlib.metadata as md

    monkeypatch.setattr(core, "_PACKAGES_LOADED", False)
    monkeypatch.setattr(core, "_PACKAGE_ERRORS", {})
    monkeypatch.setattr(md, "entry_points", lambda group=None: [EP()])
    errors = core.load_vendor_packages()
    assert errors == {"broken": "ImportError: boom"}
    assert vendor_manifest(V)["package_errors"] == {"broken": "ImportError: boom"}
    assert lookup("ZZ-A").sku == "ZZ-A"  # the others still work
