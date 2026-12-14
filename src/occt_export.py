"""Export BRep + game meshes to STEP / STL / OBJ / PLY / glTF / GLB."""
from __future__ import annotations

import base64
import json
import os
import struct

from OCC.Core.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCC.Core.Interface import Interface_Static
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.StlAPI import StlAPI_Writer
from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh

from occt_mesh import extract_triangles
from occt_game_mesh import prepare_game_mesh


ENGINE_PRESETS = {
    "godot":   {"scale": 1.0,    "up": "Y", "name": "Godot 4"},
    "unity":   {"scale": 1.0,    "up": "Y", "name": "Unity"},
    "unreal":  {"scale": 0.01,   "up": "Z", "name": "Unreal Engine"},
    "generic": {"scale": 1.0,    "up": "Y", "name": "Generic"},
}


def export_step(shape, path):
    try:
        Interface_Static.SetCVal_s("write.step.unit", "MM")
    except AttributeError:
        Interface_Static.SetCVal("write.step.unit", "MM")
    w = STEPControl_Writer()
    w.Transfer(shape, STEPControl_AsIs)
    if w.Write(path) != IFSelect_RetDone:
        raise RuntimeError(f"STEP export failed: {path}")
    return path


def export_stl(shape, path, linear_deflection=0.1, angular_deflection=0.5):
    BRepMesh_IncrementalMesh(shape, linear_deflection, False,
                             angular_deflection, True)
    w = StlAPI_Writer()
    w.ASCIIMode = True
    if not w.Write(shape, path):
        raise RuntimeError(f"STL export failed: {path}")
    return path


def export_ply(shape, path):
    verts, faces = extract_triangles(shape)
    with open(path, "w", encoding="utf-8") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(verts)}\n")
        f.write("property float x\nproperty float y\nproperty float z\n")
        f.write(f"element face {len(faces)}\n")
        f.write("property list uchar int vertex_indices\nend_header\n")
        for v in verts:
            f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for a, b, c in faces:
            f.write(f"3 {a} {b} {c}\n")
    return path


def export_obj_mtl(mesh, obj_path, mtl_name="cad_default"):
    """mesh = dict from prepare_game_mesh()."""
    mtl_path = os.path.splitext(obj_path)[0] + ".mtl"
    with open(mtl_path, "w", encoding="utf-8") as f:
        f.write(f"newmtl {mtl_name}\n")
        f.write("Ka 0.200 0.200 0.200\n")
        f.write("Kd 0.400 0.800 1.000\n")
        f.write("Ks 0.500 0.500 0.500\n")
        f.write("Ns 50.0\n")
        f.write("d 1.0\n")
        f.write("illum 2\n")

    with open(obj_path, "w", encoding="utf-8") as f:
        f.write("# pythonocc-core game mesh\n")
        f.write(f"mtllib {os.path.basename(mtl_path)}\n")
        f.write(f"o {os.path.splitext(os.path.basename(obj_path))[0]}\n")
        for v in mesh["vertices"]:
            f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for uv in mesh["uvs"]:
            f.write(f"vt {uv[0]:.6f} {uv[1]:.6f}\n")
        for n in mesh["normals"]:
            f.write(f"vn {n[0]:.6f} {n[1]:.6f} {n[2]:.6f}\n")
        f.write(f"usemtl {mtl_name}\n")
        for a, b, c in mesh["faces"]:
            f.write(f"f {a+1}/{a+1}/{a+1} {b+1}/{b+1}/{b+1} "
                    f"{c+1}/{c+1}/{c+1}\n")
    return obj_path, mtl_path


def _pack_mesh_buffers(mesh):
    """Return (buffer_bytes, bufferViews, accessors) for a game mesh."""
    pos = b"".join(struct.pack("<fff", *v) for v in mesh["vertices"])
    nrm = b"".join(struct.pack("<fff", *n) for n in mesh["normals"])
    uv  = b"".join(struct.pack("<ff",  *u) for u in mesh["uvs"])
    idx = b"".join(struct.pack("<III", *t) for t in mesh["faces"])

    def pad(b):
        return b + b"\x00" * ((-len(b)) % 4)

    pos, nrm, uv, idx = pad(pos), pad(nrm), pad(uv), pad(idx)
    buffer = pos + nrm + uv + idx

    views = [
        {"buffer": 0, "byteOffset": 0,                "byteLength": len(pos), "target": 34962},
        {"buffer": 0, "byteOffset": len(pos),         "byteLength": len(nrm), "target": 34962},
        {"buffer": 0, "byteOffset": len(pos)+len(nrm),"byteLength": len(uv),  "target": 34962},
        {"buffer": 0, "byteOffset": len(pos)+len(nrm)+len(uv),
         "byteLength": len(idx), "target": 34963},
    ]

    xs = [v[0] for v in mesh["vertices"]]
    ys = [v[1] for v in mesh["vertices"]]
    zs = [v[2] for v in mesh["vertices"]]
    accessors = [
        {"bufferView": 0, "componentType": 5126, "count": len(mesh["vertices"]),
         "type": "VEC3", "min": [min(xs), min(ys), min(zs)],
         "max": [max(xs), max(ys), max(zs)]},
        {"bufferView": 1, "componentType": 5126, "count": len(mesh["normals"]),
         "type": "VEC3"},
        {"bufferView": 2, "componentType": 5126, "count": len(mesh["uvs"]),
         "type": "VEC2"},
        {"bufferView": 3, "componentType": 5125, "count": len(mesh["faces"]) * 3,
         "type": "SCALAR"},
    ]
    return buffer, views, accessors


def _gltf_document(mesh, engine="generic", buffer_uri=None,
                   buffer_length=0, views=None, accessors=None):
    preset = ENGINE_PRESETS.get(engine, ENGINE_PRESETS["generic"])
    doc = {
        "asset": {"version": "2.0",
                  "generator": f"pythonocc-core game pipeline ({preset['name']})"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{
            "mesh": 0,
            "name": "housing",
            "scale": [preset["scale"]] * 3,
            "extras": {"engine": engine, "source_units": "mm"},
        }],
        "meshes": [{"primitives": [{
            "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
            "indices": 3,
            "mode": 4,
            "material": 0,
        }]}],
        "materials": [{
            "name": "cad_default",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.4, 0.8, 1.0, 1.0],
                "metallicFactor": 0.2,
                "roughnessFactor": 0.6,
            },
        }],
        "buffers": [{"byteLength": buffer_length}],
        "bufferViews": views,
        "accessors": accessors,
    }
    if buffer_uri is not None:
        doc["buffers"][0]["uri"] = buffer_uri
    return doc


def export_gltf(shape, path, engine="generic", weld=True, lod=0,
                uv_scale=100.0):
    """glTF 2.0 with embedded base64 buffer (text file)."""
    mesh = prepare_game_mesh(shape, weld=weld, uv_scale=uv_scale, lod=lod)
    buffer, views, accessors = _pack_mesh_buffers(mesh)
    uri = "data:application/octet-stream;base64," + base64.b64encode(buffer).decode("ascii")
    doc = _gltf_document(mesh, engine, buffer_uri=uri,
                         buffer_length=len(buffer), views=views, accessors=accessors)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
    return path


def export_glb(shape, path, engine="generic", weld=True, lod=0,
               uv_scale=100.0):
    """Binary glTF 2.0 — the primary format for Godot / Unity / Unreal."""
    mesh = prepare_game_mesh(shape, weld=weld, uv_scale=uv_scale, lod=lod)
    buffer, views, accessors = _pack_mesh_buffers(mesh)
    doc = _gltf_document(mesh, engine, buffer_uri=None,
                         buffer_length=len(buffer), views=views, accessors=accessors)

    json_bytes = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    json_bytes += b" " * ((-len(json_bytes)) % 4)
    bin_bytes = buffer + b"\x00" * ((-len(buffer)) % 4)

    total = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
    with open(path, "wb") as f:
        f.write(b"glTF")
        f.write(struct.pack("<II", 2, total))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(bin_bytes), 0x004E4942))
        f.write(bin_bytes)
    return path


def export_all(shape, outdir, basename="housing",
               linear_deflection=0.1, angular_deflection=0.5,
               engine="generic", weld=True, uv_scale=100.0, lod=0):
    os.makedirs(outdir, exist_ok=True)
    p = lambda ext: os.path.join(outdir, f"{basename}.{ext}")

    mesh = prepare_game_mesh(shape, weld=weld, uv_scale=uv_scale, lod=lod)
    results = {
        "step": export_step(shape, p("step")),
        "stl":  export_stl(shape, p("stl"), linear_deflection, angular_deflection),
        "ply":  export_ply(shape, p("ply")),
    }

    obj_path, mtl_path = export_obj_mtl(mesh, p("obj"))
    results["obj"] = obj_path
    results["mtl"] = mtl_path

    results["gltf"] = export_gltf(shape, p("gltf"), engine=engine, weld=weld,
                                  uv_scale=uv_scale, lod=lod)
    results["glb"]  = export_glb(shape,  p("glb"),  engine=engine, weld=weld,
                                  uv_scale=uv_scale, lod=lod)
    results["stats"] = mesh["stats"]
    return results
