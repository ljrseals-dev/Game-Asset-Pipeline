# WO-RENDER-01 — Host-Side meshoptimizer Evaluation

**Target:** `ljrseals-dev/Game-Asset-Pipeline`  
**Base:** current `main` at work-order creation  
**Status:** proposed implementation work order; no implementation performed in this PR  
**Upstream:** [zeux/meshoptimizer](https://github.com/zeux/meshoptimizer)

## Audit findings

- The pipeline is Python 3.12 + pythonocc-core 8.0.1.2 via conda-forge, with NumPy and pytest.
- Existing exporter directly emits STEP, STL, OBJ/MTL, PLY, glTF and GLB. GLB is the primary engine interchange format.
- Current GLB path creates a mesh via `prepare_game_mesh`, packs POSITION/NORMAL/UV/index buffers and writes glTF 2.0 chunks. There is no observed meshoptimizer integration in the inspected exporter.
- The repository README identifies pythonocc-core LGPL-3.0-or-later and OCCT LGPL-2.1 with exception. The repository's own LICENSE is MIT. These are distinct licensing layers; an added external binary/library must carry its own notices.
- The existing Python/OCC environment does not establish that a C++ toolchain is available on all supported conda platforms. A native dependency must remain optional.

## Objective

Evaluate meshoptimizer as a **host-side, opt-in post-export optimization stage** for GLB assets. Preserve the current Python/OCC exporter as the deterministic baseline and keep optimized output bytewise and structurally separate from the baseline artifact.

## Scope

1. Pin upstream meshoptimizer to a signed immutable release/commit and record SHA-256 of source archive and any built tool.
2. Verify MIT LICENSE and preserve copyright/attribution notice in generated asset documentation or credits.
3. Build only the needed host-side tool (prefer `gltfpack` where its output contract is sufficient); do not compile or link meshoptimizer into the game runtime.
4. Add an explicit CLI option such as `--optimize-mesh` that is disabled by default. If the tool is unavailable, default mode remains unchanged; opt-in mode must fail clearly rather than silently skip.
5. Keep original GLB unchanged and write optimized output to a separate path with a manifest containing input/output hashes, tool version, exact options and source commit.
6. Verify glTF 2.0/GLB validity, vertex/index counts, normals, UVs, material assignments, coordinate transforms, units, and bounds before/after optimization.
7. Add fixtures for empty meshes, degenerate triangles, duplicate vertices, invalid indices, large buffers, and repeat-run determinism.
8. Benchmark size, export/optimization time and geometry preservation on representative CAD meshes. Record raw measurements and target host/toolchain.
9. Document that the optimization executable is a host build tool; Dreamcast/SH-4 and other constrained targets receive preprocessed assets only.

## Non-goals

- No Jolt physics integration in this repository.
- No runtime dependency on meshoptimizer.
- No change to the CAD kernel, Pythonocc version, coordinate/unit conventions or default GLB output.
- No external network fetch during normal export.
- No modification of Unrealistic Engine or `dc-sdk`.

## Compatibility and security

- Build offline from a verified source archive after a separately authorized acquisition step.
- Use CMake or documented source-file subset; no unpinned FetchContent at build time.
- Record compiler/version/flags and generated binary hash.
- Run the optimizer in a bounded subprocess with fixed input/output paths, no shell interpolation, timeout and output-size limits.
- Reject symlinks/path traversal and ensure output remains under the requested output directory.
- Do not execute optimizer on untrusted assets without explicit caller authorization.
- Verify the tool's output with an independent glTF validator/parser; tool success alone is insufficient.

## Acceptance criteria

- [ ] Upstream release/commit, signed provenance where available, MIT license and SHA-256 verified.
- [ ] Baseline export output and current tests unchanged when optimization is disabled.
- [ ] Opt-in optimized output is separate and includes provenance manifest.
- [ ] Independent validation proves GLB container integrity and expected geometry/material semantics.
- [ ] Deterministic repeat-run result is measured and explained.
- [ ] Invalid/malicious input fixtures fail safely.
- [ ] Size/time/geometry benchmarks are retained as artifacts.
- [ ] Host tool builds in a pinned environment without network at build/test time.
- [ ] No SH-4 runtime dependency is introduced.
- [ ] Existing pytest pipeline suite passes.

## Required evidence in implementation PR

Record base/head SHA, meshoptimizer commit/release and hash, compiler/build flags, binary hash, exact commands, fixture results, benchmark data and CI run IDs. Mark any unrun test `NOT RUN`. Do not merge with missing or failing required CI.

## Source evidence

- meshoptimizer is MIT licensed and provides C/C++ sources and CMake build support: https://github.com/zeux/meshoptimizer
- Upstream v1.3 release was published 2026-09-25 with a verified GitHub signature: https://github.com/zeux/meshoptimizer/releases/tag/v1.3
- Current exporter and environment inspected: `src/occt_export.py`, `environment.yml`, `README.md`, `LICENSE`.

**Audit disposition:** approved for an optional host-tool prototype only. No runtime dependency and no SH-4 port are approved.
