"""Tessellate BRep to triangle mesh with configurable deflection."""
from __future__ import annotations

from typing import Any

from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh
from OCC.Core.TopExp import TopExp_Explorer
from OCC.Core.TopAbs import TopAbs_FACE
from OCC.Core.TopoDS import TopoDS_Shape, topods
from OCC.Core.BRep import BRep_Tool
from OCC.Core.TopLoc import TopLoc_Location
from OCC.Core.Poly import Poly_Triangulation


def tessellate(
    shape: TopoDS_Shape,
    linear_deflection: float = 0.1,
    angular_deflection: float = 0.5,
    parallel: bool = True,
    relative: bool = False,
) -> dict[str, Any]:
    """
    Mesh the shape in-place and return statistics.

    Parameters
    ----------
    linear_deflection : float
        Absolute (or relative if relative=True) linear deflection in model units (mm).
    angular_deflection : float
        Angular deflection in radians.
    parallel : bool
        Enable multi-threaded meshing when available.
    relative : bool
        If True, linear deflection is treated as relative to the shape size.
    """
    mesher = BRepMesh_IncrementalMesh(
        shape,
        linear_deflection,
        relative,
        angular_deflection,
        parallel,
    )
    mesher.Perform()
    return mesh_stats(shape)


def mesh_stats(shape: TopoDS_Shape) -> dict[str, Any]:
    triangles = 0
    vertices = 0
    faces = 0
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        face = topods.Face(exp.Current())
        loc = TopLoc_Location()
        tri: Poly_Triangulation | None = BRep_Tool.Triangulation(face, loc)
        if tri is not None:
            faces += 1
            triangles += tri.NbTriangles()
            vertices += tri.NbNodes()
        exp.Next()
    return {
        "brep_faces": faces,
        "triangles": triangles,
        "vertices": vertices,
    }


def extract_triangles(
    shape: TopoDS_Shape,
) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """
    Return (vertices, faces) for custom writers / viewers.

    Vertices are unique per-face (no welding). Each face entry is a triple of
    0-based indices into the vertices list.
    """
    out_verts: list[tuple[float, float, float]] = []
    out_faces: list[tuple[int, int, int]] = []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    v_offset = 0
    while exp.More():
        face = topods.Face(exp.Current())
        loc = TopLoc_Location()
        tri: Poly_Triangulation | None = BRep_Tool.Triangulation(face, loc)
        if tri is not None:
            trsf = loc.Transformation()
            for i in range(1, tri.NbNodes() + 1):
                p = tri.Node(i).Transformed(trsf)
                out_verts.append((p.X(), p.Y(), p.Z()))
            for i in range(1, tri.NbTriangles() + 1):
                t = tri.Triangle(i)
                n1, n2, n3 = t.Get()
                out_faces.append(
                    (v_offset + n1 - 1, v_offset + n2 - 1, v_offset + n3 - 1)
                )
            v_offset += tri.NbNodes()
        exp.Next()
    return out_verts, out_faces
