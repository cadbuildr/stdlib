"""A wrong value is refused with the right ones."""

import pytest

from cadbuildr.stdlib.bearings import DeepGrooveBearing
from cadbuildr.stdlib.catalogs import UnknownSku, lookup
from cadbuildr.stdlib.choices import UnknownChoice, closest, pick


def test_pick_returns_a_valid_value():
    assert pick("size", "M3", {"M3": 1, "M4": 2}) == "M3"
    assert pick("n", 32, [16, 32]) == 32


def test_a_number_and_its_text_are_the_same_choice():
    assert pick("rod", 8, ["6", "8"]) == "8"
    assert pick("rod", 8.0, ["6", "8"]) == "8"
    assert pick("bore", "32", [16, 32]) == 32
    with pytest.raises(UnknownChoice):
        pick("flag", True, ["1", "True"])


def test_the_error_names_the_closest_and_lists_all():
    with pytest.raises(UnknownChoice) as e:
        pick("wheel", "TT 65", ["TT 65x26", "N20 34x7"])
    assert str(e.value) == (
        "wheel='TT 65' is not known. Closest: 'TT 65x26'. "
        "Valid: 'TT 65x26', 'N20 34x7'"
    )
    assert isinstance(e.value, ValueError) and isinstance(e.value, KeyError)


def test_a_long_list_is_cut():
    with pytest.raises(UnknownChoice, match="and 76 more"):
        pick("n", "x", [str(i) for i in range(100)])


def test_a_library_keeps_its_own_error_type():
    class Mine(Exception):
        pass

    with pytest.raises(Mine, match="Closest: 'steel'"):
        pick("material", "stel", ("steel", "brass"), Mine)


def test_unhashable_values_are_refused_not_crashed_on():
    with pytest.raises(UnknownChoice):
        pick("size", ["M3"], {"M3": 1})


def test_closest_ignores_case():
    assert closest("nema17", ["NEMA14", "NEMA17", "NEMA23"])[0] == "NEMA17"


def test_parts_and_part_numbers_use_it():
    with pytest.raises(ValueError, match="608"):
        DeepGrooveBearing("609")
    with pytest.raises(UnknownSku, match="Closest: '1120-0005-0144'"):
        lookup("gobilda:1120-0005-014")
