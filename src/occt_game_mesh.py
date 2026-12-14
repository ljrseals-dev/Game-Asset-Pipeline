"""
Game-engine mesh post-processing.

OCCT's triangulation is per-face (no shared vertices between adjacent faces).
Game engines expect a welded, indexed mesh with normals and UVs.
"""
from __future__ import annotations

from typing import Tuple
import math

from occt_mesh import extract_triangles

Vec3 = Tuple[float, float, float]
Vec2 = Tuple[float, float]


def weld_vertices(verts, faces, tol=1e-5):
    """
    Merge vertices that are within `tol` of each other (spatial hash).
    Returns (new_verts, new_faces). Face winding is preserved.
    """
    key = lambda v: (
        round(v[0] / tol),
        round(v[1] / tol),
        round(v[2] / tol),
    )
    lookup: dict = {}
    new_verts: list[Vec3] = []
    remap: list[int] = []

    for v in verts:
        k = key(v)
        if k in lookup:
            remap.append(lookup[k])
        else:
            idx = len(new_verts)
            lookup[k] = idx
            new_verts.append(v)
            remap.append(idx)

    new_faces = []
    for a, b, c in faces:
        na, nb, nc = remap[a], remap[b], remap[c]
        if na == nb or nb == nc or na == nc:
            continue  # degenerate triangle after weld
        new_faces.append((na, nb, nc))
    return new_verts, new_faces


def compute_smooth_normals(verts, faces):
    """
    Area-weighted smooth vertex normals.
    Returns list[Vec3] the same length as verts.
    """
    nx = [0.0] * len(verts)
    ny = [0.0] * len(verts)
    nz = [0.0] * len(verts)

    for a, b, c in faces:
        ax, ay, az = verts[a]
        bx, by, bz = verts[b]
        cx, cy, cz = verts[c]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        # Cross product = 2*area*normal
        fx = uy * vz - uz * vy
        fy = uz * vx - ux * vz
        fz = ux * vy - uy * vx
        for i in (a, b, c):
            nx[i] += fx
            ny[i] += fy
            nz[i] += fz

    out = []
    for i in range(len(verts)):
        x, y, z = nx[i], ny[i], nz[i]
        L = math.sqrt(x * x + y * y + z * z) or 1.0
        out.append((x / L, y / L, z / L))
    return out


def compute_box_uvs(verts, normals, scale=1.0):
    """
    Box-projected UVs: pick the dominant normal axis per vertex, project onto
    the perpendicular plane. `scale` maps world units to UV (UV = world/scale).
    """
    inv = 1.0 / scale
    uvs: list[Vec2] = []
    for (x, y, z), (nx, ny, nz) in zip(verts, normals):
        ax, ay, az = abs(nx), abs(ny), abs(nz)
        if ax >= ay and ax >= az:
            u, v = y * inv, z * inv          # project on YZ
        elif ay >= ax and ay >= az:
            u, v = x * inv, z * inv          # project on XZ
        else:
            u, v = x * inv, y * inv          # project on XY
        uvs.append((u, v))
    return uvs


def prepare_game_mesh(shape, weld=True, weld_tol=1e-5,
                      uv_scale=100.0, lod=0):
    """
    Extract + weld + normals + UVs from an already-tessellated OCCT shape.

    Parameters
    ----------
    shape     : TopoDS_Shape with a triangulation (call tessellate() first)
    weld      : merge coincident vertices
    weld_tol  : spatial-hash tolerance (mm)
    uv_scale  : 100 -> 1 UV unit = 100 mm (typical for CAD->game)
    lod       : 0 = full; used by caller for deflection choice (metadata only)

    Returns dict with vertices, normals, uvs, faces, lod, stats.
    """
    verts, faces = extract_triangles(shape)
    if weld:
        verts, faces = weld_vertices(verts, faces, weld_tol)
    normals = compute_smooth_normals(verts, faces)
    uvs = compute_box_uvs(verts, normals, scale=uv_scale)
    return {
        "vertices": verts,
        "normals": normals,
        "uvs": uvs,
        "faces": faces,
        "lod": lod,
        "stats": {"verts": len(verts), "tris": len(faces)},
    }
