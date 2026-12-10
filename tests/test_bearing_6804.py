"""Thin-section 68xx deep-groove rows (Open Duck Mini v2 roll bearing is a 6804)."""

import pytest

from cadbuildr.stdlib.bearings.ball_bearings.deep_groove_part import DeepGrooveBearing


@pytest.mark.parametrize("model", ["6802", "6803", "6804", "6805"])
def test_68xx_rows_build(model):
    DeepGrooveBearing(model)


def test_6804_bom_mass_and_vendor():
    info = DeepGrooveBearing("6804").__bom__()
    assert info["mass_kg"] == pytest.approx(0.018)
    assert info["vendors"][0]["unit_cost"] == pytest.approx(9.99)
