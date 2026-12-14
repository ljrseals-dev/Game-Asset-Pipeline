"""Validate BRep solids and compute mass properties."""
from __future__ import annotations

from typing import Any

from OCC.Core.BRepCheck import BRepCheck_Analyzer
from OCC.Core.GProp import GProp_GProps
from OCC.Core.BRepGProp import brepgprop
from OCC.Core.TopoDS import TopoDS_Shape


def is_valid(shape: TopoDS_Shape) -> bool:
    return BRepCheck_Analyzer(shape).IsValid()


def _props(fn_s, fn_old, shape: TopoDS_Shape) -> float:
    """Call OCCT 7.8+/8.x static-style _s method, fall back to older API."""
    props = GProp_GProps()
    try:
        fn_s(shape, props)
    except AttributeError:
        fn_old(shape, props)
    return props.Mass()


def volume(shape: TopoDS_Shape) -> float:
    return _props(brepgprop.VolumeProperties_s, brepgprop.VolumeProperties, shape)


def surface_area(shape: TopoDS_Shape) -> float:
    return _props(brepgprop.SurfaceProperties_s, brepgprop.SurfaceProperties, shape)


def report(shape: TopoDS_Shape) -> dict[str, Any]:
    return {
        "valid": is_valid(shape),
        "volume_mm3": round(volume(shape), 3),
        "area_mm2": round(surface_area(shape), 3),
    }
