"""Small geometry layer: revolve profiles about any axis of a part, weld-end
bevel profiles (ASME B16.25), anchors from directions, and the closed-form
volumes the tests and the BOM use."""

from __future__ import annotations

import math
from typing import Iterable, List, Optional, Sequence, Tuple, Union

from cadbuildr.foundation import (
    Arc,
    Axis,
    Circle,
    CustomClosedShape,
    Extrusion,
    Lathe,
    Line,
    Point,
    Sketch,
    make_anchor,
)
from cadbuildr.foundation.helpers import plane_from_normal

Vec = Tuple[float, float, float]
# A profile vertex: (u, v), or ("arc", (u_mid, v_mid), (u_end, v_end)).
Vertex = Union[
    Tuple[float, float], Tuple[str, Tuple[float, float], Tuple[float, float]]
]

BEVEL_ANGLE = 37.5  # ASME B16.25 Fig. 2 / 3: 37.5 deg +/- 2.5
BEVEL_LAND = 1.6  # root face 1.6 mm +/- 0.8
COMPOUND_WALL = 22.0  # walls over 22 mm get the compound bevel (Fig. 3)
COMPOUND_HEIGHT = 19.0  # 37.5 deg up to 19 mm from the bore, then 10 deg
COMPOUND_ANGLE = 10.0
SQUARE_CUT_WALL = 3.0  # thinner walls: square cut (B16.25 para 4.1, thin wall)


# --------------------------------------------------------------------------- #
# vectors
# --------------------------------------------------------------------------- #


def add(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a: Sequence[float], k: float) -> Vec:
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def norm(a: Sequence[float]) -> float:
    return math.sqrt(dot(a, a))


def unit(a: Sequence[float]) -> Vec:
    n = norm(a)
    if n < 1e-12:
        raise ValueError("zero-length direction")
    return scale(a, 1.0 / n)


def any_perpendicular(a: Sequence[float]) -> Vec:
    a = unit(a)
    ref = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)
    return unit(cross(cross(a, ref), a))


# --------------------------------------------------------------------------- #
# sketching and revolving
# --------------------------------------------------------------------------- #


def plane(
    part, origin: Sequence[float], x_dir: Sequence[float], y_dir: Sequence[float]
):
    """A sketch plane on ``part`` through ``origin`` whose sketch u axis is
    ``x_dir`` and v axis is ``y_dir`` (both in part coordinates)."""
    normal = unit(cross(x_dir, y_dir))
    return plane_from_normal(part, tuple(origin), normal, tuple(unit(x_dir)))


def closed_shape(sketch: Sketch, loop: Sequence[Vertex]) -> CustomClosedShape:
    """A closed sketch shape from straight vertices and 3-point arcs."""
    first = loop[0]
    start = Point(sketch, float(first[0]), float(first[1]))
    current = start
    prims: List = []
    f0 = (float(first[0]), float(first[1]))

    def point(uv):
        if abs(uv[0] - f0[0]) < 1e-9 and abs(uv[1] - f0[1]) < 1e-9:
            return start
        return Point(sketch, float(uv[0]), float(uv[1]))

    for vertex in list(loop[1:]):
        if isinstance(vertex[0], str):
            _, mid, end = vertex
            m = Point(sketch, float(mid[0]), float(mid[1]))
            e = point(end)
            prims.append(Arc(current, m, e))
        else:
            e = point(vertex)
            prims.append(Line(current, e))
        current = e
    if current is not start:
        prims.append(Line(current, start))
    return CustomClosedShape(prims)


def revolve_about_axis(
    part,
    base: Sequence[float],
    axis: Sequence[float],
    radial: Sequence[float],
    profile_rz: Sequence[Vertex],
    *,
    cut: bool = False,
    angle: Optional[float] = None,
) -> Lathe:
    """Revolve a profile given as (r, z) about the line ``base + t * axis``.

    ``radial`` (perpendicular to ``axis``) is the half-plane the profile is
    drawn in; ``angle`` (degrees, default 360) sweeps from it."""
    a = unit(axis)
    r = unit(sub(radial, scale(a, dot(radial, a))))
    sk = Sketch(plane(part, base, r, a))
    shape = closed_shape(sk, profile_rz)
    zs = [v[1] if not isinstance(v[0], str) else v[2][1] for v in profile_rz]
    top = max(max(zs), 1.0)
    ax = Axis(Line(Point(sk, 0.0, 0.0), Point(sk, 0.0, top)))
    kwargs = {"cut": cut}
    if angle is not None and abs(angle - 360.0) > 1e-9:
        kwargs["angle"] = float(angle)
    op = Lathe(shape, ax, **kwargs)
    part.add_operation(op)
    return op


def revolve_z(part, profile_rz: Sequence[Vertex], *, cut: bool = False) -> Lathe:
    """Revolve an (r, z) profile about the part's own Z axis."""
    return revolve_about_axis(
        part, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), profile_rz, cut=cut
    )


def cylinder_along(
    part,
    base: Sequence[float],
    axis: Sequence[float],
    radius: float,
    length: float,
    *,
    cut: bool = False,
    start: float = 0.0,
) -> Extrusion:
    """A cylinder of ``radius`` from ``base + start * axis`` to
    ``base + length * axis`` (an extruded circle)."""
    a = unit(axis)
    x = any_perpendicular(a)
    y = cross(a, x)
    sk = Sketch(plane(part, base, x, y))
    op = Extrusion(
        Circle(Point(sk, 0.0, 0.0), radius), float(length), float(start), cut=cut
    )
    part.add_operation(op)
    return op


def anchor(part, name: str, at: Sequence[float], z_axis: Sequence[float], x_axis=None):
    """Add a named anchor at ``at`` with +Z along ``z_axis``."""
    z = unit(z_axis)
    x = unit(x_axis) if x_axis is not None else any_perpendicular(z)
    part.add_anchor(make_anchor(name, tuple(at), z_axis=z, x_axis=x))
    return part.anchor(name)


# --------------------------------------------------------------------------- #
# ASME B16.25 weld-end bevels
# --------------------------------------------------------------------------- #


def bevel_kind(wall: float) -> str:
    if wall < SQUARE_CUT_WALL:
        return "square"
    if wall <= COMPOUND_WALL:
        return "37.5"
    return "compound"


def bevel_profile(ri: float, wall: float) -> List[Tuple[float, float]]:
    """(r, setback) points along a weld end from the bore to the OD: the end
    face is at setback 0 at the bore, and the bevel sets the OD back along
    the pipe axis. Square for thin walls, 37.5 deg with a 1.6 mm land, or
    the B16.25 compound bevel (37.5 deg to 19 mm, then 10 deg)."""
    ro = ri + wall
    kind = bevel_kind(wall)
    if kind == "square":
        return [(ri, 0.0), (ro, 0.0)]
    t1 = math.tan(math.radians(BEVEL_ANGLE))
    land = (ri + BEVEL_LAND, 0.0)
    if kind == "37.5":
        return [(ri, 0.0), land, (ro, (wall - BEVEL_LAND) * t1)]
    h1 = COMPOUND_HEIGHT - BEVEL_LAND
    knee = (ri + COMPOUND_HEIGHT, h1 * t1)
    t2 = math.tan(math.radians(COMPOUND_ANGLE))
    return [(ri, 0.0), land, knee, (ro, knee[1] + (wall - COMPOUND_HEIGHT) * t2)]


def bevel_removed_area(ri: float, wall: float) -> float:
    """Volume removed by one bevel = this area revolved; returned as the
    exact revolved volume (Pappus, per triangle / trapezoid strip), mm3."""
    pts = bevel_profile(ri, wall)
    vol = 0.0
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        # Region between the end plane (z=0) and the bevel line, r0..r1:
        # integral of 2*pi*r*z(r) dr with z linear.
        if r1 <= r0:
            continue
        a = (z1 - z0) / (r1 - r0)
        b = z0 - a * r0
        vol += 2 * math.pi * (a * (r1**3 - r0**3) / 3 + b * (r1**2 - r0**2) / 2)
    return vol


def bevel_cut_profile(
    ri: float, wall: float, margin: float = 1.0
) -> Optional[List[Tuple[float, float]]]:
    """The (r, z) region a lathe cut removes to make the bevel at an end that
    sits at z=0 with the body along +z: between the end plane and the bevel
    line, extended ``margin`` past the OD and below the end plane."""
    pts = bevel_profile(ri, wall)
    if bevel_kind(wall) == "square":
        return None
    ro = ri + wall
    last_r, last_z = pts[-1]
    land_r = pts[1][0]
    loop = [(land_r, -margin)]
    loop += [p for p in pts[1:]]
    loop += [(ro + margin, last_z + margin * 0.0), (ro + margin, -margin)]
    return loop


# --------------------------------------------------------------------------- #
# closed-form volumes
# --------------------------------------------------------------------------- #


def annulus_area(od: float, id_: float) -> float:
    return math.pi / 4.0 * (od * od - id_ * id_)


def pipe_volume(od: float, id_: float, length: float) -> float:
    """(OD^2 - ID^2) * pi / 4 * L."""
    return annulus_area(od, id_) * length


def torus_segment_volume(
    od: float, id_: float, bend_radius: float, angle_deg: float
) -> float:
    """Pappus: annulus area x centre-line arc length."""
    return annulus_area(od, id_) * bend_radius * math.radians(angle_deg)


def frustum_volume(r1: float, r2: float, h: float) -> float:
    return math.pi * h / 3.0 * (r1 * r1 + r1 * r2 + r2 * r2)


def revolved_polygon_volume(points: Iterable[Tuple[float, float]]) -> float:
    """Volume of a closed (r, z) polygon revolved 360 deg about the z axis
    (Pappus via the shoelace centroid)."""
    pts = list(points)
    area2 = 0.0
    cr = 0.0
    for (r0, z0), (r1, z1) in zip(pts, pts[1:] + pts[:1]):
        c = r0 * z1 - r1 * z0
        area2 += c
        cr += (r0 + r1) * c
    area = area2 / 2.0
    if abs(area) < 1e-12:
        return 0.0
    rc = cr / (6.0 * area)
    return abs(2 * math.pi * rc * area)


def _circle_through(p1, p2, p3):
    (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = (
        (x1 * x1 + y1 * y1) * (y2 - y3)
        + (x2 * x2 + y2 * y2) * (y3 - y1)
        + (x3 * x3 + y3 * y3) * (y1 - y2)
    ) / d
    uy = (
        (x1 * x1 + y1 * y1) * (x3 - x2)
        + (x2 * x2 + y2 * y2) * (x1 - x3)
        + (x3 * x3 + y3 * y3) * (x2 - x1)
    ) / d
    return ux, uy


def densify(loop: Sequence[Vertex], n: int = 96) -> List[Tuple[float, float]]:
    """Straight-segment version of a profile with 3-point arcs (for volumes)."""
    pts: List[Tuple[float, float]] = [tuple(loop[0])]
    for v in loop[1:]:
        if isinstance(v[0], str):
            _, mid, end = v
            start = pts[-1]
            cx, cy = _circle_through(start, mid, end)
            r = math.hypot(start[0] - cx, start[1] - cy)
            a0 = math.atan2(start[1] - cy, start[0] - cx)
            am = math.atan2(mid[1] - cy, mid[0] - cx)
            a1 = math.atan2(end[1] - cy, end[0] - cx)

            # sweep from a0 through am to a1
            def norm_ang(a):
                return a % (2 * math.pi)

            sweep = norm_ang(a1 - a0)
            if norm_ang(am - a0) > sweep:
                sweep -= 2 * math.pi
            for i in range(1, n + 1):
                a = a0 + sweep * i / n
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        else:
            pts.append((float(v[0]), float(v[1])))
    if abs(pts[-1][0] - pts[0][0]) < 1e-9 and abs(pts[-1][1] - pts[0][1]) < 1e-9:
        pts.pop()
    return pts


def profile_volume(loop: Sequence[Vertex]) -> float:
    """Revolved volume of an (r, z) profile with arcs."""
    return revolved_polygon_volume(densify(loop))


def arc_point(
    center: Tuple[float, float], radius: float, angle: float
) -> Tuple[float, float]:
    return (center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle))


def arc_vertex(center, radius, a_mid, a_end):
    """A 3-point arc vertex on a circle, through ``a_mid`` to ``a_end`` (radians)."""
    return ("arc", arc_point(center, radius, a_mid), arc_point(center, radius, a_end))


def disk(center_r: float, center_z: float, radius: float) -> List[Vertex]:
    """A full circle as a closed (r, z) profile (two 3-point arcs)."""
    return [
        (center_r + radius, center_z),
        ("arc", (center_r, center_z + radius), (center_r - radius, center_z)),
        ("arc", (center_r, center_z - radius), (center_r + radius, center_z)),
    ]


def intersecting_cylinders(a: float, b: float, n: int = 400) -> float:
    """Volume of a branch cylinder (radius ``b``) that lies inside a run
    cylinder (radius ``a`` >= ``b``) on one side of the run axis: the
    integral of 2 sqrt(b^2 - y^2) sqrt(a^2 - y^2) dy over |y| < b
    (Simpson; the closed form is an elliptic integral)."""
    if b > a:
        raise ValueError("branch radius larger than run radius")
    h = 2 * b / n
    total = 0.0
    for i in range(n + 1):
        y = -b + i * h
        f = 2 * math.sqrt(max(b * b - y * y, 0.0)) * math.sqrt(max(a * a - y * y, 0.0))
        w = 1 if i in (0, n) else (4 if i % 2 else 2)
        total += w * f
    return total * h / 3.0
