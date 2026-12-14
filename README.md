# pythonocc-core CAD → Game Asset Pipeline

Parametric BRep construction, validation, tessellation, and multi-format export
(STEP / STL / OBJ+MTL / PLY / GLTF / **GLB**) using **pythonocc-core** (OCCT kernel).
Game-engine ready: welded vertices, smooth normals, box-projected UVs, engine presets.

## License awareness
- pythonocc-core — LGPL-3.0-or-later
- Open CASCADE Technology — LGPL-2.1 with exception

## Setup
```bash
conda env create -f environment.yml
conda activate pyoccenv
```

If the pinned build is unavailable, relax to `pythonocc-core>=7.8`.

## Quick start (headless)

```bash
# Godot-ready GLB
python src/cli.py --engine godot --outdir out --basename housing

# Unreal-ready GLB (node scale 0.01)
python src/cli.py --engine unreal --outdir out --basename housing

# Low-poly collision mesh
python src/cli.py --deflection 1.0 --no-fillets \
    --outdir out --basename housing_collision

# Web preview
python src/cli.py --view browser --outdir out
python -m http.server 8000 --directory out
# http://localhost:8000/viewer.html  (loads housing.glb)
```

## Outputs under `out/`

| File | Description |
|------|-------------|
| `housing.glb` | **Primary** — binary glTF 2.0 (welded + normals + UVs) |
| `housing.gltf` | Debug / web preview (base64-embedded) |
| `housing.obj` + `.mtl` | DCC interchange with normals + UVs |
| `housing.stl` | ASCII STL |
| `housing.ply` | ASCII PLY |
| `housing.step` | Parametric BRep (STEP) |

## CLI options

```
--outdir DIR          Output directory (default: out)
--basename NAME       File basename (default: housing)
--deflection F        Linear deflection (default: 0.1; smaller = finer)
--angular F           Angular deflection in radians (default: 0.5)
--no-fillets          Skip edge fillets
--engine {generic,godot,unity,unreal}
--lod N               LOD level metadata
--no-weld             Skip vertex welding
--uv-scale F          World mm per 1 UV unit (default: 100)
--view {none,desktop,browser,jupyter}
```

## Tests

```bash
pytest -q tests/test_pipeline.py
```

## Project layout

```
environment.yml
GAME_ENGINE_DOC.md
README.md
src/
  __init__.py
  occt_builder.py      # parametric housing (box, cylinder, booleans, fillets)
  occt_validate.py     # BRepCheck_Analyzer + mass properties
  occt_mesh.py         # IncrementalMesh + triangle extraction
  occt_game_mesh.py    # weld + smooth normals + box UVs
  occt_export.py       # STEP / STL / OBJ+MTL / PLY / GLTF / GLB
  occt_view.py         # SimpleGui / Jupyter / three.js browser
  cli.py               # unified entry-point
tests/
  test_pipeline.py
```

See **GAME_ENGINE_DOC.md** for units, axes, LOD strategy, collision meshes,
and engine-specific import steps.
