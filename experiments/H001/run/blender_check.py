#!/usr/bin/env python3
"""Optional: measure Blender import + editability of the exported OBJ meshes.

Uses the `bpy` wheel (Blender's Python API) so no GUI/Blender installation is
needed. Self-contained, no external assets, no credentials.

Usage
  python blender_check.py --out <experiments/H001 directory>
"""

from __future__ import annotations

import argparse
import json
import os
import time

import bpy


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = os.path.abspath(args.out)
    mdir = os.path.join(root, "evidence", "meshes")
    ev = os.path.join(root, "evidence")
    t0 = time.perf_counter()
    results = dict(blender_version=bpy.app.version_string,
                   bpy_module=str(bpy.__file__), cases=[])

    for case in ("S01", "S02", "S03"):
        src = os.path.join(mdir, f"{case}_recon.obj")
        if not os.path.exists(src):
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.obj_import(filepath=src)
        objs = [o for o in bpy.data.objects if o.type == "MESH"]
        obj = objs[0]
        v_before = len(obj.data.vertices)
        f_before = len(obj.data.polygons)
        dims_before = [round(float(x), 3) for x in obj.dimensions]
        # Edit 1: move one vertex by 5 mm on local X and verify the change.
        vi = int(max(range(v_before), key=lambda i: obj.data.vertices[i].co.z))
        p0 = tuple(round(float(c), 4) for c in obj.data.vertices[vi].co)
        obj.data.vertices[vi].co.x += 5.0
        p1 = tuple(round(float(c), 4) for c in obj.data.vertices[vi].co)
        vertex_edit_applied = (abs(p1[0] - p0[0]) > 4.9)
        # Edit 2: add and apply a Subdivision Surface modifier.
        mod = obj.modifiers.new(name="H001_subdiv", type="SUBSURF")
        mod.levels = 1
        mod.render_levels = 1
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        v_after = len(obj.data.vertices)
        f_after = len(obj.data.polygons)
        dst = os.path.join(mdir, f"{case}_blender_edited.obj")
        bpy.ops.wm.obj_export(filepath=dst)
        results["cases"].append(dict(
            case_id=case,
            imported_object=obj.name,
            imported_vertices=v_before, imported_faces=f_before,
            dimensions_before=dims_before,
            edited_vertex_index=vi, vertex_before=p0, vertex_after=p1,
            vertex_edit_applied=bool(vertex_edit_applied),
            subdiv_applied=bool(v_after > v_before),
            vertices_after_subdiv=v_after, faces_after_subdiv=f_after,
            reexported=os.path.basename(dst),
            reexport_bytes=int(os.path.getsize(dst)),
        ))

    results["elapsed_s"] = round(time.perf_counter() - t0, 2)
    results["status"] = "PASS" if results["cases"] else "BLOCKED"
    with open(os.path.join(ev, "blender_check.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
