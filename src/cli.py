#!/usr/bin/env python3
"""Unified CLI: build -> validate -> mesh -> export -> optional view."""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from occt_builder import build_housing, count_faces, count_edges
from occt_validate import report
from occt_mesh import tessellate
from occt_export import export_all


def main() -> None:
    p = argparse.ArgumentParser(
        description="pythonocc-core CAD -> game-asset pipeline"
    )
    p.add_argument("--outdir", default="out")
    p.add_argument("--basename", default="housing")
    p.add_argument("--deflection", type=float, default=0.1,
                   help="Linear deflection (smaller = finer mesh)")
    p.add_argument("--angular", type=float, default=0.5,
                   help="Angular deflection in radians")
    p.add_argument("--no-fillets", action="store_true")
    p.add_argument("--engine", choices=["generic", "godot", "unity", "unreal"],
                   default="generic", help="Target engine preset")
    p.add_argument("--lod", type=int, default=0, help="LOD level metadata")
    p.add_argument("--no-weld", action="store_true",
                   help="Skip vertex welding (keeps per-face vertices)")
    p.add_argument("--uv-scale", type=float, default=100.0,
                   help="World mm per 1 UV unit")
    p.add_argument("--view", choices=["none", "desktop", "browser", "jupyter"],
                   default="none")
    args = p.parse_args()

    print("[1/4] Building geometry...")
    shape = build_housing(apply_fillets=not args.no_fillets)
    print(f"      BRep faces={count_faces(shape)} edges={count_edges(shape)}")

    print("[2/4] Validating...")
    rep = report(shape)
    print("     ", json.dumps(rep))
    if not rep["valid"]:
        print("WARNING: BRepCheck_Analyzer reported the shape as invalid")

    print("[3/4] Tessellating...")
    stats = tessellate(
        shape,
        linear_deflection=args.deflection,
        angular_deflection=args.angular,
    )
    print("     ", json.dumps(stats))

    print("[4/4] Exporting...")
    results = export_all(
        shape, args.outdir, args.basename,
        linear_deflection=args.deflection,
        angular_deflection=args.angular,
        engine=args.engine,
        weld=not args.no_weld,
        uv_scale=args.uv_scale,
        lod=args.lod,
    )
    for fmt, path in results.items():
        if fmt == "stats":
            print(f"      mesh stats: {path}")
            continue
        size = os.path.getsize(path)
        print(f"      {fmt:5s} -> {path}  ({size:,} bytes)")

    if args.view == "desktop":
        from occt_view import view_desktop
        view_desktop(shape)
    elif args.view == "browser":
        from occt_view import view_browser
        html = view_browser(
            shape,
            html_path=os.path.join(args.outdir, "viewer.html"),
            gltf_name=args.basename + ".glb",
        )
        print(f"      HTML -> {html}")
        print(f"      Serve: python -m http.server 8000 --directory {args.outdir}")
        print(f"      Open:  http://localhost:8000/viewer.html")
    elif args.view == "jupyter":
        print(
            "Inside Jupyter:\n"
            "  from occt_view import view_jupyter\n"
            "  from occt_builder import build_housing\n"
            "  view_jupyter(build_housing())"
        )


if __name__ == "__main__":
    main()
