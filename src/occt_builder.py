"""
Parametric BRep geometry construction with pythonocc-core.

Builds a mechanical housing: base plate + body + two bearing bores +
mounting holes + optional edge fillets.
"""
from __future__ import annotations

from OCC.Core.gp import gp_Pnt, gp_Dir, gp_Ax2, gp_Trsf, gp_Vec
from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCC.Core.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCC.Core.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCC.Core.TopExp import TopExp_Explorer
from OCC.Core.TopAbs import TopAbs_EDGE, TopAbs_FACE
from OCC.Core.TopoDS import TopoDS_Shape, topods


def _translate(shape: TopoDS_Shape, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> TopoDS_Shape:
    trsf = gp_Trsf()
    trsf.SetTranslation(gp_Vec(dx, dy, dz))
    return BRepBuilderAPI_Transform(shape, trsf, True).Shape()


def build_base_plate(length: float = 120.0, width: float = 80.0, thickness: float = 10.0) -> TopoDS_Shape:
    return BRepPrimAPI_MakeBox(length, width, thickness).Shape()


def build_body(
    length: float = 90.0,
    width: float = 60.0,
    height: float = 50.0,
    z_offset: float = 10.0,
) -> TopoDS_Shape:
    body = BRepPrimAPI_MakeBox(length, width, height).Shape()
    return _translate(
        body,
        dx=(120.0 - length) / 2.0,
        dy=(80.0 - width) / 2.0,
        dz=z_offset,
    )


def build_bore(center, axis_dir, radius: float = 12.0, length: float = 70.0) -> TopoDS_Shape:
    ax2 = gp_Ax2(gp_Pnt(*center), gp_Dir(*axis_dir))
    return BRepPrimAPI_MakeCylinder(ax2, radius, length).Shape()


def build_mounting_hole(x: float, y: float, radius: float = 4.5, length: float = 12.0) -> TopoDS_Shape:
    ax2 = gp_Ax2(gp_Pnt(x, y, -1.0), gp_Dir(0, 0, 1))
    return BRepPrimAPI_MakeCylinder(ax2, radius, length).Shape()


def _apply_fillets(shape: TopoDS_Shape, radius: float = 2.0) -> TopoDS_Shape:
    """Apply a uniform fillet to all free edges. Returns original shape on failure."""
    if radius <= 0.0:
        return shape
    fillet = BRepFilletAPI_MakeFillet(shape)
    explorer = TopExp_Explorer(shape, TopAbs_EDGE)
    while explorer.More():
        edge = topods.Edge(explorer.Current())
        fillet.Add(radius, edge)
        explorer.Next()
    if fillet.NbContours() == 0:
        return shape
    fillet.Build()
    if not fillet.IsDone():
        return shape
    return fillet.Shape()


def build_housing(apply_fillets: bool = True, fillet_radius: float = 2.0) -> TopoDS_Shape:
    """
    Return the assembled BRep shape (mechanical housing).

    Features:
    - Base plate 120 x 80 x 10
    - Body 90 x 60 x 50 centered on base
    - Two horizontal bearing bores (Y-axis)
    - Four mounting holes in the base plate
    - Optional uniform edge fillets
    """
    base = build_base_plate()
    body = build_body()

    fuse = BRepAlgoAPI_Fuse(base, body)
    fuse.Build()
    if not fuse.IsDone():
        raise RuntimeError("Boolean fuse (base + body) failed")
    shape = fuse.Shape()

    # Two horizontal bearing bores (Y axis), different radii and heights
    for center, radius in [((60.0, -10.0, 35.0), 14.0), ((60.0, -10.0, 50.0), 8.0)]:
        bore = build_bore(center, (0, 1, 0), radius=radius, length=100.0)
        cut = BRepAlgoAPI_Cut(shape, bore)
        cut.Build()
        if not cut.IsDone():
            raise RuntimeError(f"Boolean cut (bore r={radius}) failed")
        shape = cut.Shape()

    # Four mounting holes in the base plate
    for hx, hy in [(8.0, 8.0), (112.0, 8.0), (8.0, 72.0), (112.0, 72.0)]:
        cut = BRepAlgoAPI_Cut(shape, build_mounting_hole(hx, hy))
        cut.Build()
        if not cut.IsDone():
            raise RuntimeError(f"Boolean cut (hole {hx},{hy}) failed")
        shape = cut.Shape()

    if apply_fillets:
        shape = _apply_fillets(shape, fillet_radius)
    return shape


def count_faces(shape: TopoDS_Shape) -> int:
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    n = 0
    while exp.More():
        n += 1
        exp.Next()
    return n


def count_edges(shape: TopoDS_Shape) -> int:
    exp = TopExp_Explorer(shape, TopAbs_EDGE)
    n = 0
    while exp.More():
        n += 1
        exp.Next()
    return n


if __name__ == "__main__":
    s = build_housing()
    print(f"faces={count_faces(s)} edges={count_edges(s)}")
