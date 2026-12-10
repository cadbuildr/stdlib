"""Wire table against the battery-pack research map §2.6 ([S95]..[S98])."""

import pytest

from cadbuildr.stdlib.standards._common import OutOfRange, UnknownSize
from cadbuildr.stdlib.standards.wire import AWG, ampacity, silicone_od, wire_for


def test_rows_match_the_map():
    rows = {a: (w.bare_d, w.area, w.amps_single, w.amps_3core) for a, w in AWG.items()}
    assert rows[4] == (5.2, 21.2, 120.0, 70.0)
    assert rows[10] == (2.6, 5.3, 52.0, 30.0)
    assert rows[22] == (0.64, 0.33, 3.5, 2.0)
    assert rows[7] == (None, None, None, None)


def test_ampacity_and_derating():
    assert ampacity(12) == 34.0 and ampacity(12, cores=3) == 20.0
    assert ampacity(12, ambient=35) == pytest.approx(34.0 * 0.82)
    assert wire_for(30) == 12 and wire_for(30, cores=3) == 10 and wire_for(100) == 4
    with pytest.raises(UnknownSize):
        ampacity(7)
    with pytest.raises(OutOfRange):
        wire_for(500)


def test_silicone_od_known_and_unknown():
    assert silicone_od(10) == (5.0, 5.5) and silicone_od(14) == (3.4, 3.4)
    with pytest.raises(UnknownSize, match="measure"):
        silicone_od(7)
