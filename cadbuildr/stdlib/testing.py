"""Checks on the built solids, for the tests of a library or a vendor catalog.

Everything runs in process with the ``castiron`` kernel: no kernel API and no
token. Install ``cadbuildr-stdlib[testing]``.

* :func:`assert_sound_mesh` — the part builds to closed solids, with no folded
  faces.
* :func:`assert_no_overlaps` — no two parts of an assembly share volume.

A volume or IoU comparison does not replace the first check: a flap folded out
of a face encloses no volume, so only the mesh topology shows it.
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, NamedTuple, Optional

__all__ = [
    "MeshFaults",
    "assert_no_overlaps",
    "assert_sound_mesh",
    "built_mesh",
    "mesh_faults",
    "part_frame_mesher",
]

#: Vertices closer than this (mm) are one vertex.
WELD = 1e-5
#: Folded area (mm²) below this is tessellation noise.
FOLD_TOL = 0.5


class MeshFaults(NamedTuple):
    """What :func:`mesh_faults` found; all zero for a sound mesh."""

    open_edges: int
    #: Length of the open edges, mm.
    open_length: float
    #: Area of the flaps folded back onto their neighbour, mm².
    folded_area: float


def built_mesh(obj: Any) -> tuple[Any, Any]:
    """``(vertices, triangles)`` of a part or assembly, welded, as placed."""
    import castiron
    import numpy as np

    vertices, triangles, count = [], [], 0
    for mesh in castiron.compile_meshes(obj):
        if not mesh.get("triangles"):
            continue
        v = np.asarray(mesh["vertices"], float).reshape(-1, 3)
        vertices.append(v)
        triangles.append(np.asarray(mesh["triangles"], np.int64).reshape(-1, 3) + count)
        count += len(v)
    if not vertices:
        raise ValueError(f"{type(obj).__name__} builds no geometry")
    return _weld(np.concatenate(vertices), np.concatenate(triangles))


def _weld(vertices: Any, triangles: Any) -> tuple[Any, Any]:
    import numpy as np

    _, first, index = np.unique(
        np.round(vertices / WELD).astype(np.int64), axis=0, return_index=True, return_inverse=True
    )
    t = index.reshape(-1)[triangles]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    return vertices[first], t


def _faults(vertices: Any, triangles: Any) -> MeshFaults:
    import numpy as np

    v, t = _weld(np.asarray(vertices, float), np.asarray(triangles, np.int64))

    # Closed: every edge is walked as often one way as the other. Bodies that
    # touch along an edge (four faces on it) stay balanced.
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    way = np.where(edges[:, 0] < edges[:, 1], 1, -1)
    pairs, index = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True)
    index = index.reshape(-1)
    unbalanced = pairs[np.bincount(index, way) != 0]
    length = float(np.linalg.norm(v[unbalanced[:, 0]] - v[unbalanced[:, 1]], axis=1).sum())

    # Folded: two faces on an edge with opposite normals.
    cross = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    area = np.linalg.norm(cross, axis=1) / 2
    keep = area > 1e-6
    normal = cross / np.where(keep, 2 * area, 1.0)[:, None]
    face = np.tile(np.arange(len(t)), 3)
    solid = keep[face]
    face, index = face[solid], index[solid]
    order = np.argsort(index, kind="stable")
    face, index = face[order], index[order]
    counts = np.bincount(index, minlength=len(pairs))
    start = np.concatenate([[0], np.cumsum(counts)[:-1]])[counts == 2]
    a, b = face[start], face[start + 1]
    folded = (normal[a] * normal[b]).sum(axis=1) < -0.9999
    folded_area = float(np.minimum(area[a], area[b])[folded].sum())
    return MeshFaults(len(unbalanced), length, folded_area)


def mesh_faults(obj: Any) -> MeshFaults:
    """Open edges and folded faces of the mesh ``obj`` builds to."""
    return _faults(*built_mesh(obj))


def assert_sound_mesh(obj: Any, *, fold_tol: float = FOLD_TOL) -> None:
    """Fail unless ``obj`` builds to closed solids without folded faces."""
    faults = mesh_faults(obj)
    name = type(obj).__name__
    assert faults.open_edges == 0, (
        f"{name}: {faults.open_edges} open edges, {faults.open_length:.2f} mm in all"
    )
    assert faults.folded_area < fold_tol, (
        f"{name}: {faults.folded_area:.2f} mm2 of folded faces; put the holes in the "
        "sketch profile, or cut convex pieces before joining them"
    )


def part_frame_mesher(assembly: Any) -> Callable[[Any], tuple[Any, Any]]:
    """A ``mesher`` for ``assembly.check_interference(exact=True, mesher=...)``.

    ``castiron`` returns placed vertices; the interference check wants each
    part in its own frame.
    """
    import numpy as np
    from cadbuildr.foundation.interference import _walk

    leaves = {id(leaf.root): leaf for leaf in _walk(assembly)[0]}

    def mesher(root: Any) -> tuple[Any, Any]:
        vertices, triangles = built_mesh(root)
        leaf = leaves[id(root)]
        local = (vertices - np.asarray(leaf.translation)) @ np.asarray(leaf.rotation)
        return local, triangles

    return mesher


def assert_no_overlaps(assembly: Any, *, allow: Optional[Iterable[Any]] = None) -> None:
    """Fail if two parts share volume, or if a part cannot be meshed.

    ``allow`` lists the intended overlaps (press fits, cosmetic threads), as
    in ``check_interference``.
    """
    found = assembly.check_interference(
        exact=True, allow=allow, mesher=part_frame_mesher(assembly)
    )
    assert not found, "; ".join(
        f"{r.path_a} / {r.path_b}: {r.status} {r.volume or 0:.3f} mm3 {r.reason or ''}".strip()
        for r in found
    )
