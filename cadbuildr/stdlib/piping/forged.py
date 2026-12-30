"""ASME B16.11 forged fittings, class 3000, NPS 1/2 - 4: socket-weld and
threaded elbows (90 / 45), tees and couplings, and MSS SP-83 threaded
unions. Threads are cosmetic ASME B1.20.1 NPT: the threaded bore is the
1:16 taper cone at the internal thread's minor diameter (E1 - h at the
face), with the thread data on ``part.thread``; a helical tapered thread
needs a kernel op foundation does not have (its ``Thread`` is cylindrical).

Frames: the fitting centre (where the axes cross) is the origin; ``end_a``
points along -Z, ``end_b`` along +Z (couplings, tees) or the bend direction
(elbows, in the XZ plane), ``branch`` along +X. End anchors sit where the
mating pipe end stops: 1.6 mm short of the socket bottom (SW, the ASME
B31.1 / B31.3 expansion gap) or at the made-up depth L1 + 3 threads (THD).

Volumes are integrated numerically from the same solids the kernel builds
(midpoint rule on a 48^3 grid; within about 4 % of the kernel solid).
Simplification: elbow and tee bodies keep the socket-wall / band OD all
the way to the centre (B16.11 fixes the end bands and minimum walls; the
forging shape between is the maker's), so masses read high.
"""

from __future__ import annotations

import math
from typing import Any, List, Sequence, Tuple

from cadbuildr.foundation import Extrusion, Sketch
from cadbuildr.foundation.library import OneOf
from cadbuildr.stdlib._library import piping_part as part

from . import _geom as g
from ._base import COLORS, PipingPart
from .errors import NonStandardFitting
from .spec import pipe_spec
from .tables.b1611 import NPT_TAPER, SW3000, THD3000, UNION3000, npt
from .tables.sizes import canonical_nps

__all__ = [
    "SocketWeldCoupling",
    "SocketWeldElbow",
    "SocketWeldTee",
    "ThreadedCoupling",
    "ThreadedElbow",
    "ThreadedTee",
    "ThreadedUnion",
]

SW_GAP = 1.6  # ASME B31.1 127.3 / B31.3 Fig. 328.5.2C: ~1.6 mm before welding
WRENCH_TURNS = 3  # B1.20.1: wrench make-up L3 = 3 threads


class _Solid:
    """Axisymmetric primitive (r(z) profile about an axis) for the numeric volume."""

    def __init__(self, base, axis, profile, cut):
        self.base, self.axis, self.cut = base, g.unit(axis), cut
        self.profile = profile  # list of (z0, z1, r0, r1) frusta, or ("ball", r)

    def contains(self, p) -> bool:
        d = g.sub(p, self.base)
        if self.profile[0] == "ball":
            return g.dot(d, d) <= self.profile[1] ** 2
        z = g.dot(d, self.axis)
        rr = g.dot(d, d) - z * z
        for z0, z1, r0, r1 in self.profile:
            if z0 <= z <= z1:
                r = r0 + (r1 - r0) * (z - z0) / (z1 - z0)
                return rr <= r * r
        return False

    def bounds(self):
        if self.profile[0] == "ball":
            r = self.profile[1]
            return [(c - r, c + r) for c in self.base]
        rmax = max(max(r0, r1) for _, _, r0, r1 in self.profile)
        zs = [self.profile[0][0], self.profile[-1][1]]
        pts = [g.add(self.base, g.scale(self.axis, z)) for z in zs]
        return [
            (min(a[i], b[i]) - rmax, max(a[i], b[i]) + rmax)
            for i, (a, b) in [(k, pts) for k in range(3)]
        ]


class ForgedBase(PipingPart):
    def _start(self, standard):
        self._setup(
            standard=standard,
            material="carbon steel",
            estimated=[
                "body at the end-band / socket-wall OD up to the centre (forging shape is the maker's)"
            ],
        )
        self.solids: List[_Solid] = []
        self.volume_cache: dict = {}

    def _frustum(self, base, axis, z0, z1, r0, r1, *, cut=False):
        """A cone frustum (r0 at z0, r1 at z1) about ``axis`` through ``base``."""
        loop = [(0.0, z0), (r0, z0), (r1, z1), (0.0, z1)]
        g.revolve_about_axis(self, base, axis, g.any_perpendicular(axis), loop, cut=cut)
        self.solids.append(_Solid(base, axis, [(z0, z1, r0, r1)], cut))

    def _cyl(self, base, axis, r, z0, z1, *, cut=False):
        self._frustum(base, axis, z0, z1, r, r, cut=cut)

    def _ball(self, center, r):
        loop = [(0.0, -r), ("arc", (r, 0.0), (0.0, r))]
        g.revolve_about_axis(self, center, (0, 0, 1), (1, 0, 0), loop)
        self.solids.append(_Solid(center, (0, 0, 1), ("ball", r), False))

    def volume_mm3(self) -> float:
        if "grid" not in self.volume_cache:
            self.volume_cache["grid"] = _grid_volume(self.solids)
        return self.volume_cache["grid"]

    def _thread_bore(self, face, into, depth, t):
        """Cosmetic tapered internal NPT: minor-diameter cone from the face."""
        r_face = (t["E1"] - t["h"]) / 2
        r_in = r_face - NPT_TAPER * depth / 2
        self._frustum(face, into, -1.0, depth, r_face + NPT_TAPER / 2, r_in, cut=True)
        return r_in


def _grid_volume(solids: Sequence[_Solid], n: int = 48) -> float:
    adds = [s for s in solids if not s.cut]
    cuts = [s for s in solids if s.cut]
    box = [b for s in adds for b in [s.bounds()]]
    lo = [min(b[i][0] for b in box) for i in range(3)]
    hi = [max(b[i][1] for b in box) for i in range(3)]
    h = [(hi[i] - lo[i]) / n for i in range(3)]
    count = 0
    for i in range(n):
        x = lo[0] + (i + 0.5) * h[0]
        for j in range(n):
            y = lo[1] + (j + 0.5) * h[1]
            for k in range(n):
                p = (x, y, lo[2] + (k + 0.5) * h[2])
                if any(s.contains(p) for s in adds) and not any(
                    s.contains(p) for s in cuts
                ):
                    count += 1
    return count * h[0] * h[1] * h[2]


def _dirs(
    kind: str, angle: float = 90.0
) -> List[Tuple[str, Tuple[float, float, float]]]:
    th = math.radians(angle)
    if kind == "elbow":
        return [
            ("end_a", (0.0, 0.0, -1.0)),
            ("end_b", (math.sin(th), 0.0, math.cos(th))),
        ]
    if kind == "tee":
        return [
            ("end_a", (0.0, 0.0, -1.0)),
            ("end_b", (0.0, 0.0, 1.0)),
            ("branch", (1.0, 0.0, 0.0)),
        ]
    return [("end_a", (0.0, 0.0, -1.0)), ("end_b", (0.0, 0.0, 1.0))]


def _sw_row(nps: Any, owner: str):
    key = canonical_nps(nps, table=SW3000, owner=owner)
    return key, SW3000[key]


def _thd_row(nps: Any, owner: str):
    key = canonical_nps(nps, table=THD3000, owner=owner)
    return key, THD3000[key]


class _SocketWeldFitting(ForgedBase):
    def _build(self, nps, kind, angle=90.0):
        if kind == "elbow" and angle not in (90.0, 45.0):
            raise NonStandardFitting(
                f"B16.11 elbows are 90 or 45 degrees, not {angle:g}"
            )
        key, row = _sw_row(nps, type(self).__name__)
        self._start("ASME B16.11 class 3000 socket-weld")
        self.nps, self.row, self.kind = key, row, kind
        spec = pipe_spec(key, "80")
        B, J, D, C, G = row["B"], row["J"], row["D"], row["C"], row["G"]
        R = B / 2 + C  # hub radius
        if kind == "coupling":
            E = row["E"]
            half = E / 2 + J
            self.length = 2 * half
            self._cyl((0, 0, 0), (0, 0, 1), R, -half, half)
            self._cyl((0, 0, 0), (0, 0, 1), D / 2, -half - 1, half + 1, cut=True)
            for s in (1, -1):
                self._cyl((0, 0, s * half), (0, 0, -s), B / 2, -1.0, J, cut=True)
            bottoms = {"end_a": E / 2, "end_b": E / 2}
        else:
            A = row["A90"] if angle == 90.0 else row["A45"]
            self.A = A
            dirs = _dirs(kind, angle)
            for _, d in dirs:
                self._cyl((0, 0, 0), d, R, 0.0, A + J)
            if kind == "elbow":
                self._ball((0, 0, 0), R)
            for _, d in dirs:
                self._cyl(
                    (0, 0, 0),
                    d,
                    D / 2,
                    -D / 2 if kind == "elbow" else 0.0,
                    A + J + 1,
                    cut=True,
                )
                self._cyl(g.scale(d, A + J), g.scale(d, -1), B / 2, -1.0, J, cut=True)
            if kind == "tee":
                self._cyl(
                    (0, 0, 0), (0, 0, 1), D / 2, -(A + J + 1), A + J + 1, cut=True
                )
            bottoms = {name: A for name, _ in dirs}
        for name, d in _dirs(kind, angle):
            at = g.scale(d, bottoms[name] + SW_GAP)
            x = (0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0)
            self._end(name, at, d, x, nps=key, od=spec.od, end="SW")
        self.paint(COLORS["carbon steel"])

    def describe(self) -> str:
        what = f"{self.kind} {getattr(self, 'angle', '')}".strip()
        return f"SW {what} NPS {self.nps} class 3000"


@part(
    category="Piping/Forged fittings",
    name="Socket-weld elbow (B16.11)",
    standard="ASME B16.11 class 3000",
    description="Forged socket-weld elbow 90/45: hubs to the socket wall, socket bores and depths per B16.11.",
    example={"nps": "1", "angle": 90},
)
class SocketWeldElbow(_SocketWeldFitting):
    """ASME B16.11 class 3000 socket-weld elbow.

    Example::

        from cadbuildr.stdlib.piping import SocketWeldElbow

        SocketWeldElbow(nps="1", angle=90)

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, -23.6), facing
    -Z; ``end_b`` PipeEnd at (23.6, 0, 0), facing +X.

    Args:
        nps: nominal pipe size (1/2 - 4).
        angle: 90 or 45.
    """

    def __init__(self, nps: OneOf[list(SW3000)] = "1", angle: OneOf[[90, 45]] = 90):
        self.angle = float(angle)
        self._build(nps, "elbow", float(angle))


@part(
    category="Piping/Forged fittings",
    name="Socket-weld tee (B16.11)",
    standard="ASME B16.11 class 3000",
    description="Forged socket-weld equal tee.",
    example={"nps": "1"},
)
class SocketWeldTee(_SocketWeldFitting):
    """ASME B16.11 class 3000 socket-weld equal tee.

    Example::

        from cadbuildr.stdlib.piping import SocketWeldTee

        SocketWeldTee(nps="1")

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, -23.6), facing
    -Z; ``end_b`` PipeEnd at (0, 0, 23.6), facing +Z; ``branch`` PipeEnd at
    (23.6, 0, 0), facing +X.

    Args:
        nps: nominal pipe size (1/2 - 4).
    """

    def __init__(self, nps: OneOf[list(SW3000)] = "1"):
        self._build(nps, "tee")


@part(
    category="Piping/Forged fittings",
    name="Socket-weld coupling (B16.11)",
    standard="ASME B16.11 class 3000",
    description="Forged socket-weld full coupling.",
    example={"nps": "1"},
)
class SocketWeldCoupling(_SocketWeldFitting):
    """ASME B16.11 class 3000 socket-weld full coupling.

    Example::

        from cadbuildr.stdlib.piping import SocketWeldCoupling

        SocketWeldCoupling(nps="1")

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, -8.1), facing
    -Z; ``end_b`` PipeEnd at (0, 0, 8.1), facing +Z.

    Args:
        nps: nominal pipe size (1/2 - 4).
    """

    def __init__(self, nps: OneOf[list(SW3000)] = "1"):
        self._build(nps, "coupling")


class _ThreadedFitting(ForgedBase):
    def _build(self, nps, kind, angle=90.0):
        if kind == "elbow" and angle not in (90.0, 45.0):
            raise NonStandardFitting(
                f"B16.11 elbows are 90 or 45 degrees, not {angle:g}"
            )
        key, row = _thd_row(nps, type(self).__name__)
        self._start("ASME B16.11 class 3000 threaded, NPT ASME B1.20.1")
        self.nps, self.row, self.kind = key, row, kind
        t = npt(key)
        self.thread = t
        made_up = t["L1"] + WRENCH_TURNS * t["p"]
        thread_len = max(
            row["B"], made_up
        )  # B16.11 B is a minimum; the pipe must make up
        self.thread_length = thread_len
        if kind == "coupling":
            W, Rc = row["W"], row["Wd"] / 2
            self.length = W
            self._cyl((0, 0, 0), (0, 0, 1), Rc, -W / 2, W / 2)
            r_in = None
            for s in (1, -1):
                r_in = self._thread_bore((0, 0, s * W / 2), (0, 0, -s), W / 2 + 0.5, t)
            depth = {"end_a": W / 2, "end_b": W / 2}
        else:
            A, R = (row["A90"] if angle == 90.0 else row["A45"]), row["H"] / 2
            self.A = A
            dirs = _dirs(kind, angle)
            for _, d in dirs:
                self._cyl((0, 0, 0), d, R, 0.0, A)
            if kind == "elbow":
                self._ball((0, 0, 0), R)
            for _, d in dirs:
                r_in = self._thread_bore(g.scale(d, A), g.scale(d, -1), thread_len, t)
                self._cyl(
                    (0, 0, 0),
                    d,
                    r_in,
                    -r_in if kind == "elbow" else 0.0,
                    A - thread_len + 0.5,
                    cut=True,
                )
            if kind == "tee":
                self._cyl(
                    (0, 0, 0),
                    (0, 0, 1),
                    r_in,
                    -(A - thread_len + 0.5),
                    A - thread_len + 0.5,
                    cut=True,
                )
            depth = {name: A for name, _ in dirs}
        for name, d in _dirs(kind, angle):
            at = g.scale(d, depth[name] - made_up)
            x = (0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0)
            self._end(name, at, d, x, nps=key, end="THD", gender="female")
        self.paint(COLORS["carbon steel"])

    def describe(self) -> str:
        what = f"{self.kind} {getattr(self, 'angle', '')}".strip()
        return f"THD {what} NPS {self.nps} class 3000 NPT"


@part(
    category="Piping/Forged fittings",
    name="Threaded elbow (B16.11)",
    standard="ASME B16.11 class 3000, NPT ASME B1.20.1 (cosmetic)",
    description="Forged threaded elbow 90/45 with cosmetic tapered NPT bores.",
    example={"nps": "1", "angle": 90},
)
class ThreadedElbow(_ThreadedFitting):
    """ASME B16.11 class 3000 threaded elbow.

    Example::

        from cadbuildr.stdlib.piping import ThreadedElbow

        ThreadedElbow(nps="1", angle=90)

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, -27.21),
    facing -Z; ``end_b`` PipeEnd at (27.21, 0, 0), facing +X.

    Args:
        nps: nominal pipe size (1/2 - 4).
        angle: 90 or 45.
    """

    def __init__(self, nps: OneOf[list(THD3000)] = "1", angle: OneOf[[90, 45]] = 90):
        self.angle = float(angle)
        self._build(nps, "elbow", float(angle))


@part(
    category="Piping/Forged fittings",
    name="Threaded tee (B16.11)",
    standard="ASME B16.11 class 3000, NPT ASME B1.20.1 (cosmetic)",
    description="Forged threaded equal tee with cosmetic tapered NPT bores.",
    example={"nps": "1"},
)
class ThreadedTee(_ThreadedFitting):
    """ASME B16.11 class 3000 threaded equal tee.

    Example::

        from cadbuildr.stdlib.piping import ThreadedTee

        ThreadedTee(nps="1")

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, -27.21),
    facing -Z; ``end_b`` PipeEnd at (0, 0, 27.21), facing +Z; ``branch``
    PipeEnd at (27.21, 0, 0), facing +X.

    Args:
        nps: nominal pipe size (1/2 - 4).
    """

    def __init__(self, nps: OneOf[list(THD3000)] = "1"):
        self._build(nps, "tee")


@part(
    category="Piping/Forged fittings",
    name="Threaded coupling (B16.11)",
    standard="ASME B16.11 class 3000, NPT ASME B1.20.1 (cosmetic)",
    description="Forged threaded full coupling, tapered NPT from both ends.",
    example={"nps": "1"},
)
class ThreadedCoupling(_ThreadedFitting):
    """ASME B16.11 class 3000 threaded full coupling.

    Example::

        from cadbuildr.stdlib.piping import ThreadedCoupling

        ThreadedCoupling(nps="1")

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, -13.21),
    facing -Z; ``end_b`` PipeEnd at (0, 0, 13.21), facing +Z.

    Args:
        nps: nominal pipe size (1/2 - 4).
    """

    def __init__(self, nps: OneOf[list(THD3000)] = "1"):
        self._build(nps, "coupling")


@part(
    category="Piping/Forged fittings",
    name="Threaded union (MSS SP-83)",
    standard="MSS SP-83 class 3000, NPT ASME B1.20.1 (cosmetic)",
    description="Forged threaded union: two hex ends and the union nut, one body, NPT both ends.",
    example={"nps": "1"},
)
class ThreadedUnion(ForgedBase):
    """MSS SP-83 class 3000 threaded union (laying length ``L``, nut ``N``
    across flats), modelled as one body: female end, nut, male end.

    Example::

        from cadbuildr.stdlib.piping import ThreadedUnion

        ThreadedUnion(nps="1")

    Interfaces (default inputs, mm): ``end_a`` PipeEnd at (0, 0, -14.21),
    facing -Z; ``end_b`` PipeEnd at (0, 0, 14.21), facing +Z.

    Args:
        nps: nominal pipe size (1/2 - 3).
    """

    def __init__(self, nps: OneOf[list(UNION3000)] = "1"):
        key = canonical_nps(nps, table=UNION3000, owner="ThreadedUnion")
        row = UNION3000[key]
        self._start("MSS SP-83 class 3000, NPT ASME B1.20.1")
        self.nps, self.kind = key, "union"
        t = npt(key)
        self.thread = t
        L, N = row["L"], row["N"]
        thd = THD3000.get(key) or THD3000["3"]
        end_af = thd["H"]  # Estimated: end hexes = the B16.11 band OD
        self.estimated += [
            "end hexes across flats = B16.11 class 3000 band OD; nut length 0.4 L, "
            "end hexes 0.3 L each (SP-83 fixes L and the nut size only)",
        ]
        self.length = L
        seg = [
            (-L / 2, -0.2 * L, end_af),
            (-0.2 * L, 0.2 * L, N),
            (0.2 * L, L / 2, end_af),
        ]
        for z0, z1, af in seg:
            self._hex(af, z0, z1)
        made_up = t["L1"] + WRENCH_TURNS * t["p"]
        depth = min(0.3 * L, max(made_up, t["L2"]))
        r_in = None
        for s in (1, -1):
            r_in = self._thread_bore((0, 0, s * L / 2), (0, 0, -s), depth, t)
        self._cyl(
            (0, 0, 0),
            (0, 0, 1),
            r_in,
            -L / 2 + depth - 0.5,
            L / 2 - depth + 0.5,
            cut=True,
        )
        for name, s in (("end_a", -1), ("end_b", 1)):
            self._end(
                name,
                (0, 0, s * (L / 2 - made_up)),
                (0, 0, s),
                (1, 0, 0),
                nps=key,
                end="THD",
                gender="female",
            )
        self.paint(COLORS["carbon steel"])

    def _hex(self, af, z0, z1):
        rc = af / math.sqrt(3)
        sk = Sketch(g.plane(self, (0, 0, z0), (1, 0, 0), (0, 1, 0)))
        pts = [
            (rc * math.cos(math.radians(60 * i)), rc * math.sin(math.radians(60 * i)))
            for i in range(6)
        ]
        sk.pencil.move_to(*pts[0])
        for p in pts[1:]:
            sk.pencil.line_to(*p)
        self.add_operation(Extrusion(sk.pencil.close(), z1 - z0))
        self.solids.append(_Hex(af, z0, z1))

    def describe(self) -> str:
        return f"THD union NPS {self.nps} class 3000 NPT"


class _Hex(_Solid):
    def __init__(self, af, z0, z1):
        self.af, self.z0, self.z1, self.cut = af, z0, z1, False

    def contains(self, p) -> bool:
        if not self.z0 <= p[2] <= self.z1:
            return False
        rf = self.af / 2
        for k in range(3):
            a = math.radians(30 + 60 * k)
            if abs(p[0] * math.cos(a) + p[1] * math.sin(a)) > rf:
                return False
        return True

    def bounds(self):
        rc = self.af / math.sqrt(3)
        return [(-rc, rc), (-rc, rc), (self.z0, self.z1)]
