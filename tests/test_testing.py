"""The mesh and overlap checks catch what they claim to, on known shapes."""

import pytest

np = pytest.importorskip("numpy")

from cadbuildr.foundation import Assembly, Circle, Extrusion, Part, Point, Rectangle, Sketch
from cadbuildr.stdlib import testing as T


def box_mesh():
    v = np.array([[x, y, z] for x in (0, 10) for y in (0, 10) for z in (0, 10)], float)
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    t = [tri for a, b, c, d in quads for tri in ((a, b, c), (a, c, d))]
    return v, np.array(t)


def test_a_box_has_no_faults():
    assert T._faults(*box_mesh()) == (0, 0.0, 0.0)


def test_a_missing_triangle_is_open():
    v, t = box_mesh()
    faults = T._faults(v, t[1:])
    assert faults.open_edges == 3
    assert faults.open_length == pytest.approx(20 + 10 * 2**0.5)


def test_bodies_sharing_an_edge_are_closed():
    v, t = box_mesh()
    both = np.concatenate([v, v + (10, 10, 0)]), np.concatenate([t, t + len(v)])
    assert T._faults(*both).open_edges == 0


def test_a_flap_is_folded_but_closed():
    v, t = box_mesh()
    # A triangle and its reverse on one edge of the box: no gap, no volume.
    v = np.concatenate([v, [[20.0, 5.0, 0.0]]])
    a, b, c = t[0]
    flap = np.array([[b, a, 8], [a, b, 8]])
    faults = T._faults(v, np.concatenate([t, flap]))
    assert faults.open_edges == 0
    # The flap's free edges carry its two faces back to back.
    assert faults.folded_area > 1


class Plate(Part):
    def __init__(self, bore: float):
        s = Sketch(self.xy())
        self.add_operation(
            Extrusion(Rectangle.from_center_and_sides(Point(s, 0, 0), 30, 30), 5)
        )
        self.add_operation(Extrusion(Circle(Point(s, 0, 0), bore / 2), 5, cut=True))


class Pin(Part):
    def __init__(self):
        s = Sketch(self.xy())
        self.add_operation(Extrusion(Circle(Point(s, 0, 0), 4), 20))


class PinInPlate(Assembly):
    def __init__(self, bore: float, shift: float = 40.0):
        for thing in (Plate(bore), Pin()):
            self.add_component(thing)
            thing.translate([shift, 0.0, 3.0])


def test_built_parts():
    pytest.importorskip("castiron")
    T.assert_sound_mesh(Plate(9))
    pytest.importorskip("manifold3d")
    T.assert_no_overlaps(PinInPlate(9))
    with pytest.raises(AssertionError, match="mm3"):
        T.assert_no_overlaps(PinInPlate(7))
