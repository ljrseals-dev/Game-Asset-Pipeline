"""End-to-end tests (headless)."""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from occt_builder import build_housing, count_faces, count_edges
from occt_validate import is_valid, volume, surface_area, report
from occt_mesh import tessellate, mesh_stats, extract_triangles
from occt_export import export_all, export_glb
from occt_game_mesh import weld_vertices, prepare_game_mesh


@pytest.fixture(scope="module")
def shape():
    return build_housing(apply_fillets=True)


def test_geometry_valid(shape):
    assert is_valid(shape)
    assert volume(shape) > 0
    assert surface_area(shape) > 0
    assert count_faces(shape) > 10
    assert count_edges(shape) > 20


def test_report(shape):
    rep = report(shape)
    assert rep["valid"] is True
    assert rep["volume_mm3"] > 0 and rep["area_mm2"] > 0


def test_tessellate(shape):
    stats = tessellate(shape, 0.2, 0.5)
    assert stats["triangles"] > 0 and stats["vertices"] > 0
    assert mesh_stats(shape)["triangles"] == stats["triangles"]


def test_extract_triangles(shape):
    tessellate(shape, 0.3)
    verts, faces = extract_triangles(shape)
    assert verts and faces
    n = len(verts)
    for a, b, c in faces:
        assert 0 <= a < n and 0 <= b < n and 0 <= c < n


def test_export_all(shape, tmp_path):
    tessellate(shape, 0.25)
    out = export_all(shape, str(tmp_path), "t", 0.25)
    for k in ("step", "stl", "obj", "ply", "gltf", "glb"):
        assert k in out and os.path.getsize(out[k]) > 0


def test_no_fillets_builds():
    s = build_housing(apply_fillets=False)
    assert is_valid(s) and volume(s) > 0


def test_glb_header(tmp_path):
    shape = build_housing()
    tessellate(shape, 0.3)
    path = export_glb(shape, str(tmp_path / "t.glb"), engine="godot")
    with open(path, "rb") as f:
        magic = f.read(4)
    assert magic == b"glTF"
    assert os.path.getsize(path) > 100


def test_weld_reduces_vertices():
    shape = build_housing()
    tessellate(shape, 0.3)
    v0, f0 = extract_triangles(shape)
    v1, f1 = weld_vertices(v0, f0)
    assert len(v1) < len(v0)
    assert len(f1) <= len(f0)


def test_game_mesh_has_normals_and_uvs():
    shape = build_housing()
    tessellate(shape, 0.3)
    m = prepare_game_mesh(shape)
    assert len(m["normals"]) == len(m["vertices"])
    assert len(m["uvs"]) == len(m["vertices"])
    assert m["stats"]["tris"] > 0
