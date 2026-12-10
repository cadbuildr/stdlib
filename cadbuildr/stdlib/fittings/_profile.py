"""Shared geometry helpers for the fittings parts (bodies of revolution)."""

from __future__ import annotations

from typing import Iterable, Tuple

from cadbuildr.foundation import Axis, Lathe, Line, Point, Sketch

STEEL = "#9ea4ab"
BRASS = "#c9a44c"
NICKEL = "#c7ccd1"


def revolve(part, rz: Iterable[Tuple[float, float]], cut: bool = False):
    """Revolve the closed (r, z) polygon ``rz`` (part frame, r >= 0) about +Z."""
    pts = list(rz)
    s = Sketch(part.xz())
    s.pencil.move_to(*pts[0])
    for r, z in pts[1:]:
        s.pencil.line_to(r, z)
    shape = s.pencil.close()
    op = Lathe(shape, Axis(Line(s.origin, Point(s, 0.0, 1.0))), cut=cut)
    part.add_operation(op)
    return op
