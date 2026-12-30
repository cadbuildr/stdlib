"""ASME B16.9 butt-welding fittings: elbows, tees, reducers, caps and lap-joint
stub ends. Every fitting is hollow, has the wall of the schedule it is
ordered in, and ASME B16.25 weld bevels on every weld end (37.5 deg, 1.6 mm
land; compound over 22 mm; square under 3 mm). Dimensions:
:mod:`cadbuildr.stdlib.piping.tables.b169`.

Frames: ``end_a`` is at the origin with the fitting body along +Z; every
end anchor's +Z points out of the end and its +X toward the fitting's centre
of bend (elbows) or its branch (tees).
"""

from __future__ import annotations

import math
from typing import Any, ClassVar, List, Optional, Tuple

from cadbuildr.foundation.library import Num, OneOf
from cadbuildr.stdlib._library import piping_part as part

from . import _geom as g
from ._base import COLORS, PipingPart
from .errors import NonStandardFitting, UnknownSize
from .spec import PipeSpec, pipe_spec
from .tables import b169
from .tables.pipe import SCHEDULES
from .tables.sizes import canonical_nps

__all__ = ["Cap", "Elbow", "Reducer", "StubEnd", "Tee", "elbow_geometry"]


def _bevel_cut(part, base, into, ri, wall):
    """Cut the B16.25 bevel at a weld end at ``base`` whose body runs along ``into``."""
    loop = g.bevel_cut_profile(ri, wall)
    if loop is None:
        return 0.0
    g.revolve_about_axis(part, base, into, g.any_perpendicular(into), loop, cut=True)
    return g.bevel_removed_area(ri, wall)


def _bw_params(spec: PipeSpec) -> dict:
    return dict(nps=spec.nps, schedule=spec.schedule, od=spec.od, end="BW")


def elbow_geometry(nps: str, angle: float, radius: str) -> Tuple[float, float, float]:
    """(bend radius R, centre-to-end A, straight tangent per end) for a B16.9
    elbow: R is the 90-degree centre-to-end of the radius series; a 45 has
    the tabulated B, and any length past R tan(angle/2) is a straight
    tangent."""
    radius = str(radius).upper()
    if radius not in ("LR", "SR"):
        raise NonStandardFitting(
            f"Elbow: radius {radius!r}; choose LR or SR (ASME B16.9)"
        )
    if angle not in (90, 45):
        raise NonStandardFitting(
            f"Elbow: ASME B16.9 makes 90 and 45 degree elbows, not {angle:g}"
        )
    if radius == "SR":
        if angle == 45:
            raise NonStandardFitting(
                "Elbow: ASME B16.9 has no short-radius 45 elbow; use LR"
            )
        if nps not in b169.ELBOW_SR90:
            raise UnknownSize(
                f"Elbow: short-radius elbows start at NPS 1 (B16.9 Table 7), not {nps}"
            )
        r = b169.ELBOW_SR90[nps]
        return r, r, 0.0
    r = b169.ELBOW_LR90[nps]
    if angle == 90:
        return r, r, 0.0
    a = b169.ELBOW_LR45[nps]
    return r, a, max(0.0, a - r * math.tan(math.radians(22.5)))


@part(
    category="Piping/Butt-weld fittings",
    name="Elbow (B16.9)",
    standard="ASME B16.9 (LR / SR 90, LR 45), bevels ASME B16.25",
    description="Butt-weld elbow, hollow torus segment with the schedule wall and 37.5 degree bevels.",
    configurations={
        "NPS 2 LR 90 Sch 40": dict(nps="2", angle=90, radius="LR"),
        "NPS 4 SR 90 Sch 40": dict(nps="4", angle=90, radius="SR"),
        "NPS 6 LR 45 Sch 80": dict(nps="6", angle=45, schedule="80"),
    },
    example={"nps": "2", "angle": 90, "radius": "LR"},
)
class Elbow(PipingPart):
    """ASME B16.9 butt-weld elbow. Inlet ``end_a`` at the origin (flow +Z),
    bending toward +X in the XZ plane about a centre at (R, 0, tangent).

    Example::

        from cadbuildr.stdlib.piping import Elbow

        Elbow(nps="2", angle=90, radius="LR")

    Other interfaces (default inputs, mm): ``end_b`` PipeEnd at (76.2, 0,
    76.2), facing +X.

    Args:
        nps: nominal pipe size.
        angle: 90 or 45 (degrees).
        radius: LR (long radius, R = 1.5 NPS) or SR (short radius, R = NPS).
        schedule: wall schedule.
        material: carbon steel or stainless steel.
    """

    def __init__(
        self,
        nps: OneOf[list(b169.ELBOW_LR90)] = "2",
        angle: OneOf[[90, 45]] = 90,
        radius: OneOf[["LR", "SR"]] = "LR",
        schedule: OneOf[list(SCHEDULES)] = "40",
        material: OneOf[["carbon steel", "stainless steel"]] = "carbon steel",
    ):
        key = canonical_nps(nps, table=b169.ELBOW_LR90, owner="Elbow")
        angle = float(angle)
        spec = pipe_spec(key, schedule, material)
        self._setup(standard="ASME B16.9", material=material)
        R, A, t = elbow_geometry(key, angle, radius)
        self.spec, self.angle, self.radius_kind = spec, angle, str(radius).upper()
        self.bend_radius, self.center_to_end, self.tangent = R, A, t
        th = math.radians(angle)
        ri, ro = spec.ri, spec.ro
        center = (R, 0.0, t)
        arc_end = g.add(center, (-R * math.cos(th), 0.0, R * math.sin(th)))
        d_out = (math.sin(th), 0.0, math.cos(th))
        end_b = g.add(arc_end, g.scale(d_out, t))
        self.outlet = end_b
        # solids, then bores, then bevels
        g.revolve_about_axis(
            self, center, (0, 1, 0), (-1, 0, 0), g.disk(R, 0.0, ro), angle=angle
        )
        if t > 1e-3:
            g.cylinder_along(self, (0, 0, 0), (0, 0, 1), ro, t)
            g.cylinder_along(self, arc_end, d_out, ro, t)
        g.revolve_about_axis(
            self,
            center,
            (0, 1, 0),
            (-1, 0, 0),
            g.disk(R, 0.0, ri),
            angle=angle,
            cut=True,
        )
        if t > 1e-3:
            g.cylinder_along(self, (0, 0, -1), (0, 0, 1), ri, t + 1, cut=True)
            g.cylinder_along(self, arc_end, d_out, ri, t + 1, cut=True)
        removed = _bevel_cut(self, (0, 0, 0), (0, 0, 1), ri, spec.wall)
        removed += _bevel_cut(self, end_b, g.scale(d_out, -1), ri, spec.wall)
        self.arc_length = R * th
        self.solid_volume = (
            g.torus_segment_volume(spec.od, spec.id, R, angle)
            + 2 * g.pipe_volume(spec.od, spec.id, t)
            - removed
        )
        params = _bw_params(spec)
        self._end("end_a", (0, 0, 0), (0, 0, -1), (1, 0, 0), **params)
        self._end("end_b", end_b, d_out, (math.cos(th), 0.0, -math.sin(th)), **params)
        self.paint(COLORS[material])

    @property
    def centerline_length(self) -> float:
        """Arc length R * angle plus the two tangents (mm)."""
        return self.arc_length + 2 * self.tangent

    def describe(self) -> str:
        return f"Elbow {self.radius_kind} {self.angle:g} NPS {self.spec.nps} Sch {self.spec.schedule}"


@part(
    category="Piping/Butt-weld fittings",
    name="Tee (B16.9)",
    standard="ASME B16.9 (straight and reducing outlet), bevels ASME B16.25",
    description="Butt-weld equal or reducing tee, hollow run and branch, schedule walls, bevelled ends.",
    configurations={
        "NPS 2 equal": dict(nps="2"),
        "NPS 4 x 2 reducing": dict(nps="4", branch="2"),
    },
    example={"nps": "4", "branch": "2"},
)
class Tee(PipingPart):
    """ASME B16.9 tee: run along Z (``end_a`` at z=-C, ``end_b`` at z=+C),
    branch along +X (``branch`` at x=M).

    Example::

        from cadbuildr.stdlib.piping import Tee

        Tee(nps="2")

    Args:
        nps: run size.
        branch: branch size (default: equal tee); a reducing outlet must be in B16.9 Table 9.
        schedule: wall schedule (run and branch).
        material: carbon steel or stainless steel.
    """

    def __init__(
        self,
        nps: OneOf[list(b169.TEE)] = "2",
        branch: Optional[str] = None,
        schedule: OneOf[list(SCHEDULES)] = "40",
        material: OneOf[["carbon steel", "stainless steel"]] = "carbon steel",
    ):
        key = canonical_nps(nps, table=b169.TEE, owner="Tee")
        bkey = (
            key
            if branch is None
            else canonical_nps(branch, table=b169.TEE, owner="Tee")
        )
        C = b169.TEE[key]
        if bkey == key:
            M = C
        elif (key, bkey) in b169.REDUCING_TEE_M:
            M = b169.REDUCING_TEE_M[(key, bkey)]
        else:
            options = [b for (r, b) in b169.REDUCING_TEE_M if r == key]
            raise NonStandardFitting(
                f"Tee: ASME B16.9 has no {key} x {bkey} reducing tee; branches for "
                f"NPS {key}: {', '.join(options) or 'none'}"
            )
        run = pipe_spec(key, schedule, material)
        br = pipe_spec(bkey, schedule, material)
        self._setup(standard="ASME B16.9", material=material)
        self.spec, self.branch_spec, self.C, self.M = run, br, C, M
        a, ai, b, bi = run.ro, run.ri, br.ro, br.ri
        g.cylinder_along(self, (0, 0, -C), (0, 0, 1), a, 2 * C)
        g.cylinder_along(self, (0, 0, 0), (1, 0, 0), b, M)
        g.cylinder_along(self, (0, 0, -C - 1), (0, 0, 1), ai, 2 * C + 2, cut=True)
        g.cylinder_along(self, (0, 0, 0), (1, 0, 0), bi, M + 1, cut=True)
        removed = _bevel_cut(self, (0, 0, -C), (0, 0, 1), ai, run.wall)
        removed += _bevel_cut(self, (0, 0, C), (0, 0, -1), ai, run.wall)
        removed += _bevel_cut(self, (M, 0, 0), (-1, 0, 0), bi, br.wall)
        self.solid_volume = (
            math.pi * (a * a - ai * ai) * 2 * C
            + math.pi * b * b * M
            - g.intersecting_cylinders(a, b)
            - (math.pi * bi * bi * M - g.intersecting_cylinders(ai, bi))
            - removed
        )
        self.estimated = [
            "crotch: modelled as two intersecting cylinders (B16.9 tees are "
            "drawn with a contoured outlet; the standard fixes only C, M and walls)"
        ]
        self._end("end_a", (0, 0, -C), (0, 0, -1), (1, 0, 0), **_bw_params(run))
        self._end("end_b", (0, 0, C), (0, 0, 1), (1, 0, 0), **_bw_params(run))
        self._end("branch", (M, 0, 0), (1, 0, 0), (0, 0, 1), **_bw_params(br))
        self.paint(COLORS[material])

    def describe(self) -> str:
        size = (
            self.spec.nps
            if self.branch_spec.nps == self.spec.nps
            else f"{self.spec.nps} x {self.branch_spec.nps}"
        )
        return f"Tee NPS {size} Sch {self.spec.schedule}"


@part(
    category="Piping/Butt-weld fittings",
    name="Reducer (B16.9)",
    standard="ASME B16.9 (concentric / eccentric), bevels ASME B16.25",
    description="Butt-weld concentric or eccentric reducer, hollow cone with straight weld ends.",
    configurations={
        "NPS 4 x 2 concentric": dict(nps="4", small="2"),
        "NPS 6 x 4 eccentric": dict(nps="6", small="4", eccentric=True),
    },
    example={"nps": "4", "small": "2"},
)
class Reducer(PipingPart):
    """ASME B16.9 reducer, large end ``end_a`` at z=0, small end ``end_b``
    at z=H. Eccentric reducers keep the -Y side flat (pump suctions: flat on
    top, turn it with ``connect(..., roll=180)``).

    Example::

        from cadbuildr.stdlib.piping import Reducer

        Reducer(nps="4", small="2")

    Args:
        nps: large end size.
        small: small end size (must be a B16.9 combination).
        eccentric: flat-on-one-side (eccentric) instead of concentric.
        schedule: wall schedule (both ends).
        material: carbon steel or stainless steel.
    """

    STRAIGHT_FRACTION: ClassVar[float] = 0.15

    def __init__(
        self,
        nps: OneOf[list(b169.REDUCER_H)] = "4",
        small: str = "2",
        eccentric: bool = False,
        schedule: OneOf[list(SCHEDULES)] = "40",
        material: OneOf[["carbon steel", "stainless steel"]] = "carbon steel",
    ):
        key = canonical_nps(nps, table=b169.REDUCER_H, owner="Reducer")
        skey = canonical_nps(small, owner="Reducer")
        if skey not in b169.REDUCER_SMALL_ENDS[key]:
            raise NonStandardFitting(
                f"Reducer: ASME B16.9 has no {key} x {skey} reducer; small ends for "
                f"NPS {key}: {', '.join(b169.REDUCER_SMALL_ENDS[key])}"
            )
        big, sm = pipe_spec(key, schedule, material), pipe_spec(
            skey, schedule, material
        )
        H = b169.REDUCER_H[key]
        s = self.STRAIGHT_FRACTION * H
        self._setup(
            standard="ASME B16.9",
            material=material,
            estimated=[
                f"straight weld-end length {self.STRAIGHT_FRACTION:g} H each end "
                "(B16.9 fixes only H and the end diameters)"
            ],
        )
        self.spec, self.small_spec, self.H, self.eccentric = big, sm, H, bool(eccentric)
        R1, r1, R2, r2 = big.ro, big.ri, sm.ro, sm.ri
        if not eccentric:
            pa = g.bevel_profile(r1, big.wall)
            pb = g.bevel_profile(r2, sm.wall)
            loop = (
                list(pa)
                + [(R1, s), (R2, H - s)]
                + [(r, H - z) for r, z in reversed(pb)]
                + [(r2, H - s), (r1, s)]
            )
            g.revolve_z(self, loop)
            self.solid_volume = g.revolved_polygon_volume(loop)
            off = 0.0
        else:
            off = R1 - R2  # small end centre moves to y = -off: flat side at y = -R1
            g.cylinder_along(self, (0, 0, 0), (0, 0, 1), R1, s)
            self._loft(R1, (0.0, 0.0), s, R2, (0.0, -off), H - s, cut=False)
            g.cylinder_along(self, (0, -off, H - s), (0, 0, 1), R2, s)
            g.cylinder_along(self, (0, 0, -1), (0, 0, 1), r1, s + 1, cut=True)
            self._loft(r1, (0.0, 0.0), s, r2, (0.0, -off), H - s, cut=True)
            g.cylinder_along(self, (0, -off, H - s), (0, 0, 1), r2, s + 1, cut=True)
            removed = _bevel_cut(self, (0, 0, 0), (0, 0, 1), r1, big.wall)
            removed += _bevel_cut(self, (0, -off, H), (0, 0, -1), r2, sm.wall)
            # Cavalieri: an oblique frustum has the volume of the right one.
            self.solid_volume = (
                g.pipe_volume(big.od, big.id, s)
                + g.pipe_volume(sm.od, sm.id, s)
                + g.frustum_volume(R1, R2, H - 2 * s)
                - g.frustum_volume(r1, r2, H - 2 * s)
                - removed
            )
        self.offset = off
        self._end("end_a", (0, 0, 0), (0, 0, -1), (0, -1, 0), **_bw_params(big))
        self._end("end_b", (0, -off, H), (0, 0, 1), (0, -1, 0), **_bw_params(sm))
        self.paint(COLORS[material])

    def _loft(self, ra, ca, za, rb, cb, zb, *, cut):
        from cadbuildr.foundation import Circle, Loft, Point, Sketch

        sa = Sketch(g.plane(self, (0, 0, za), (1, 0, 0), (0, 1, 0)))
        sb = Sketch(g.plane(self, (0, 0, zb), (1, 0, 0), (0, 1, 0)))
        shapes = [
            Circle(Point(sa, ca[0], ca[1]), ra),
            Circle(Point(sb, cb[0], cb[1]), rb),
        ]
        self.add_operation(Loft(shapes, cut=cut))

    def describe(self) -> str:
        kind = "eccentric" if self.eccentric else "concentric"
        return f"Reducer {kind} NPS {self.spec.nps} x {self.small_spec.nps} Sch {self.spec.schedule}"


# Torispherical stand-in for the 2:1 ellipsoidal head (ASME BPVC VIII-1
# UG-32(d): crown radius 0.9 D, knuckle 0.17 D).
CROWN, KNUCKLE = 0.9, 0.17


def cap_profile(spec: PipeSpec, E: float) -> List[Any]:
    """(r, z) lathe profile of a B16.9 cap of length ``E``: weld end at z=0."""
    D, t = spec.od, spec.wall
    Ro = D / 2
    L, r = CROWN * D, KNUCKLE * D
    dz = math.sqrt((L - r) ** 2 - (Ro - r) ** 2)
    h = L - dz  # head depth (outer)
    zk = E - h
    if zk <= 0:
        raise NonStandardFitting("Cap: head deeper than the B16.9 length E")
    zc = zk - dz
    phi = math.atan2(dz, Ro - r)  # knuckle-to-crown tangent angle
    k = (Ro - r, zk)
    c = (0.0, zc)
    loop: List[Any] = list(g.bevel_profile(spec.ri, t))
    loop.append((Ro, zk))
    loop.append(g.arc_vertex(k, r, phi / 2, phi))
    loop.append(g.arc_vertex(c, L, (phi + math.pi / 2) / 2, math.pi / 2))
    loop.append((0.0, zc + L - t))
    loop.append(g.arc_vertex(c, L - t, (phi + math.pi / 2) / 2, phi))
    loop.append(g.arc_vertex(k, r - t, phi / 2, 0.0))
    return loop


@part(
    category="Piping/Butt-weld fittings",
    name="Cap (B16.9)",
    standard="ASME B16.9 Table 12, bevel ASME B16.25",
    description="Butt-weld pipe cap: skirt and dished head of the schedule wall, bevelled weld end.",
    example={"nps": "4"},
)
class Cap(PipingPart):
    """ASME B16.9 cap, weld end ``end_a`` at z=0, head toward +Z.

    Example::

        from cadbuildr.stdlib.piping import Cap

        Cap(nps="4", schedule="40", material="carbon steel")

    Args:
        nps: nominal pipe size.
        schedule: wall schedule.
        material: carbon steel or stainless steel.
    """

    def __init__(
        self,
        nps: OneOf[list(b169.CAP_E)] = "4",
        schedule: OneOf[list(SCHEDULES)] = "40",
        material: OneOf[["carbon steel", "stainless steel"]] = "carbon steel",
    ):
        key = canonical_nps(nps, table=b169.CAP_E, owner="Cap")
        spec = pipe_spec(key, schedule, material)
        self._setup(
            standard="ASME B16.9",
            material=material,
            estimated=[
                "head shape: 2:1 ellipsoidal as the UG-32(d) torisphere "
                "(crown 0.9 D, knuckle 0.17 D); B16.9 fixes only E"
            ],
        )
        self.spec, self.E = spec, b169.CAP_E[key]
        loop = cap_profile(spec, self.E)
        g.revolve_z(self, loop)
        self.solid_volume = g.profile_volume(loop)
        self._end("end_a", (0, 0, 0), (0, 0, -1), (1, 0, 0), **_bw_params(spec))
        self.paint(COLORS[material])

    def describe(self) -> str:
        return f"Cap NPS {self.spec.nps} Sch {self.spec.schedule}"


@part(
    category="Piping/Butt-weld fittings",
    name="Stub end (lap joint)",
    standard="ASME B16.9 / MSS SP-43 long pattern",
    description="Lap-joint stub end: weld end, barrel and lap with its fillet; a LapJointFlange slides on.",
    example={"nps": "4"},
)
class StubEnd(PipingPart):
    """Lap-joint stub end: weld end ``end_a`` at z=0, lap face ``face`` at
    z=F (gasket side), ``lap`` on the back of the lap for the flange.

    Example::

        from cadbuildr.stdlib.piping import StubEnd

        StubEnd(nps="4", schedule="40", material="carbon steel")

    Args:
        nps: nominal pipe size.
        schedule: wall schedule (wall and lap thickness).
        material: carbon steel or stainless steel.
    """

    def __init__(
        self,
        nps: OneOf[list(b169.STUB_END)] = "4",
        schedule: OneOf[list(SCHEDULES)] = "40",
        material: OneOf[["carbon steel", "stainless steel"]] = "carbon steel",
    ):
        from .interfaces import LapSeat

        key = canonical_nps(nps, table=b169.STUB_END, owner="StubEnd")
        spec = pipe_spec(key, schedule, material)
        row = b169.STUB_END[key]
        G, F, R = row["G"], row["F"], row["R"]
        t, ri, ro = spec.wall, spec.ri, spec.ro
        self._setup(standard="ASME B16.9 / MSS SP-43", material=material)
        self.spec, self.G, self.F, self.R = spec, G, F, R
        zb = F - t  # lap back face
        center = (ro + R, zb - R)
        loop: List[Any] = list(g.bevel_profile(ri, t))
        loop.append((ro, zb - R))
        loop.append(g.arc_vertex(center, R, math.radians(135), math.radians(90)))
        loop += [(G / 2, zb), (G / 2, F), (ri, F)]
        g.revolve_z(self, loop)
        self.solid_volume = g.profile_volume(loop)
        self._end("end_a", (0, 0, 0), (0, 0, -1), (1, 0, 0), **_bw_params(spec))
        self._end(
            "face",
            (0, 0, F),
            (0, 0, 1),
            (1, 0, 0),
            nps=key,
            od=None,
            end="FLG",
            facing="RF",
        )
        g.anchor(self, "lap", (0, 0, zb), (0, 0, -1), (1, 0, 0))
        self.add_interface(LapSeat(nps=key), "lap")
        self.paint(COLORS[material])

    def describe(self) -> str:
        return f"Stub end NPS {self.spec.nps} Sch {self.spec.schedule}"
