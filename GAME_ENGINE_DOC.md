# Game Engine Import Contract — pythonocc-core CAD Pipeline

This document defines how generated assets are structured and how to import
them into Godot 4, Unity, and Unreal Engine 5.

## 1. Units and axes

| Engine          | Preset   | Node scale | Up axis | Source |
|-----------------|----------|-----------|---------|--------|
| Godot 4         | `godot`  | 1.0       | Y       | mm     |
| Unity 2022+     | `unity`  | 1.0       | Y       | mm     |
| Unreal Engine 5 | `unreal` | 0.01      | Z       | mm     |
| Generic / web   | `generic`| 1.0       | Y       | mm     |

- CAD geometry is authored in **millimeters**.
- The glTF/GLB node carries `scale` per engine preset, so the mesh data
  itself is engine-agnostic.
- glTF is **right-handed, Y-up** by spec. Unreal is **left-handed, Z-up** —
  the engine handles the handedness flip on import; we only set the scale.

## 2. Exported formats

| File          | Purpose                                |
|---------------|----------------------------------------|
| `*.glb`       | **Primary** — binary glTF 2.0          |
| `*.gltf`      | Debug / web preview (base64-embedded)  |
| `*.obj`+`mtl` | DCC interchange (Blender, Maya, Max)   |
| `*.stl`       | 3D printing / CAD                       |
| `*.ply`       | Point-cloud / scan interchange         |
| `*.step`      | Parametric source of truth             |

## 3. Mesh conventions (game-ready)

- **Welded vertices**: coincident vertices merged (default tolerance 1e-5 mm).
- **Indexed triangles**: no per-face duplication.
- **Smooth area-weighted normals**: one normal per welded vertex.
- **Box-projected UVs**: 1 UV unit = 100 mm world space (override with
  `--uv-scale`).
- **Winding**: CCW front-facing (glTF spec). If CAD fillet faces are
  inverted, enable "double-sided" in the engine material.

## 4. LOD strategy

| LOD | Linear deflection | Angular | Typical tris |
|-----|-------------------|---------|--------------|
| 0   | 0.05 – 0.10       | 0.3     | 20k – 80k    |
| 1   | 0.20              | 0.5     | 5k – 20k     |
| 2   | 0.50              | 0.8     | 1k – 5k      |
| 3   | 1.00              | 1.0     | 200 – 1k     |

Generate each LOD by re-running the CLI with a different `--deflection` and
`--basename housing_lod1` etc., then import as a LOD group in the engine.

## 5. Collision meshes

- Export a **separate low-deflection mesh** (`--deflection 1.0`) as
  `housing_collision.glb`.
- In Godot: attach as `StaticBody3D` → `CollisionShape3D` → "Create
  Trimesh Shape".
- In Unity: mark as `MeshCollider` with **Convex** ON if the hull is
  acceptable, otherwise use the mesh directly.
- In Unreal: use as a `StaticMesh` with **Simple Collision** enabled; for
  complex meshes enable **Use Complex Collision as Simple**.

## 6. Material slots

- Default material name: `cad_default` (PBR: baseColor 0.4/0.8/1.0,
  metallic 0.2, roughness 0.6).
- One material slot per exported mesh. For multi-material parts, split the
  BRep by face color before export and run the exporter per sub-shape.

## 7. Engine-specific import steps

### Godot 4
1. Copy `housing.glb` into `res://assets/`.
2. In the FileSystem dock, select the `.glb` → Import tab.
3. Set **Scale** = 1.0, **Mesh → Force Disable Mesh Compression** = off for
   CAD fidelity.
4. Drag into the scene; the node already carries the correct scale.

### Unity 2022+
1. Drop `housing.glb` into `Assets/Models/`.
2. Model importer: **Scale Factor** = 1, **Convert Units** = ON.
3. **Normals** = Import, **Tangents** = Calculate Mikktspace.
4. Enable **Generate Colliders** only if you want a default MeshCollider.

### Unreal Engine 5
1. Copy `housing.glb` into `Content/CAD/`.
2. Import dialog: **Import Uniform Scale** = 1.0 (the node scale 0.01
   handles mm→cm).
3. **Normal Import Method** = Compute Normals, **Generate Lightmap UVs** = ON.
4. Set **Collision Complexity** = Use Complex Collision as Simple for
   accurate CAD collision.

## 8. Reproducibility

- The exporter is deterministic: same shape + same deflection → identical
  vertex order → identical GLB bytes.
- Pin `pythonocc-core` and OCCT versions in `environment.yml` to guarantee
  bit-identical exports across machines.

## 9. License

- pythonocc-core: LGPL-3.0-or-later
- OCCT: LGPL-2.1 with exception
- Generated geometry: yours (no license imposed by OCCT on user data)
