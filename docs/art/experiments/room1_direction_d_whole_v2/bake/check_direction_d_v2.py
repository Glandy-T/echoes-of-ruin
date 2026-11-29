"""Read-back QA for Direction-D v2. Run with Blender in background."""
from pathlib import Path
import hashlib
import json
import re

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
OUT = HERE / "lighting"
BLEND = HERE / "room1_direction_d_whole_v2.blend"
LAMP = HERE / "lamp_segments.json"
MANIFEST = HERE / "bake_manifest.json"


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def exr(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    values = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(values)
    return image.size[:], values.reshape(-1, 4)[:, :3]


bpy.ops.wm.open_mainfile(filepath=str(BLEND))
lamp = json.loads(LAMP.read_text(encoding="utf-8"))
report = {"schema": "room1-direction-d-whole-v2-lightmap-qa", "lamp_sha256": sha(LAMP),
          "checks": {}, "images": [], "failures": []}
coves = sorted((obj for obj in bpy.data.objects if obj.name.startswith("DirectionDV2_ContinuousCove_")), key=lambda obj: obj.name)
report["checks"]["cove_count"] = len(coves)
report["checks"]["hidden_legacy_ribbons"] = sorted(obj.name for obj in bpy.data.objects if obj.name.startswith("ContinuousRibbon_") and obj.hide_render)
if len(coves) != 4: report["failures"].append("expected four continuous v2 coves")
if len(report["checks"]["hidden_legacy_ribbons"]) != 4: report["failures"].append("legacy ribbons still render")
geometry = []
for cove in coves:
    points = [cove.matrix_world @ vertex.co for vertex in cove.data.vertices]
    span = max(point.z for point in points) - min(point.z for point in points)
    color = cove.data.color_attributes.get("LampProfile")
    scales = [float(item.color[0]) for item in color.data] if color else []
    row = {"name": cove.name, "z_span_m": round(span, 6), "vertex_colour": bool(color),
           "vertex_colour_range": [min(scales), max(scales)] if scales else None,
           "vertex_count": len(cove.data.vertices)}
    geometry.append(row)
    if abs(span - .225) > .0001 or not color or len(cove.data.vertices) < 10:
        report["failures"].append("invalid continuous diffuser: " + cove.name)
report["checks"]["cove_geometry"] = geometry

names = ["room_closed", "room_open", "door_closed", "door_open", "P12_open"] + [f"P{i:02d}_closed" for i in range(1, 21)]
for name in names:
    raw, final = OUT / f"{name}_raw.exr", OUT / f"{name}.exr"
    if not raw.is_file() or not final.is_file():
        report["failures"].append("missing HDR pair: " + name); continue
    size, values = exr(final)
    row = {"name": name, "size": list(size), "raw_sha256": sha(raw), "final_sha256": sha(final),
           "raw_final_differ": sha(raw) != sha(final), "finite": bool(np.isfinite(values).all()),
           "rgb_range": [float(values.min()), float(values.max())], "rgb_stddev": float(values.std())}
    report["images"].append(row)
    if not row["finite"] or values.max() <= 0 or values.std() <= 1e-6:
        report["failures"].append("invalid irradiance distribution: " + name)

receivers = sorted((o for o in bpy.data.objects if re.fullmatch(r"R19_P\d\d_closed_receiver", o.name)), key=lambda o:o.name)
shell = bpy.data.objects.get("R19_shell_receiver")
audit_ns = {}
exec(compile((REPO / "scripts/dev/room1_uv2_audit.py").read_text(encoding="utf-8"), "room1_uv2_audit.py", "exec"), audit_ns)
audit = audit_ns["audit_uv2_layout"]
per_pod = {obj.name: audit([obj]) for obj in receivers}
shell_audit = audit([shell]) if shell else {"error": "missing shell"}
report["checks"]["uv2_closed_per_pod"] = per_pod
report["checks"]["uv2_shell"] = shell_audit
for name, row in {**per_pod, "shell": shell_audit}.items():
    if row.get("uv_degenerate_triangle_count") or row.get("out_of_atlas_vertex_count") or row.get("positive_area_overlap_count"):
        report["failures"].append("UV2 audit failed: " + name)

active = {"lid_interior": "P12_lid_interior.png", "lid_backing": "P12_lid_backing.png",
          "lid_window_seal": "P12_lid_window_seal.png", "lid_window_frame": "P12_lid_window_frame.png"}
bound = {}
for material in bpy.data.materials:
    if not material.name.startswith("R19_P12_") or not material.use_nodes: continue
    paths = [Path(bpy.path.abspath(node.image.filepath)).name for node in material.node_tree.nodes if node.type == "TEX_IMAGE" and node.image]
    for role, filename in active.items():
        if material.name == "R19_P12_" + role: bound[role] = filename in paths
report["checks"]["p12_active_lid_bound"] = bound
if set(bound) != set(active) or not all(bound.values()): report["failures"].append("P12 active-lid maps were not all bound")

(HERE / "bake_check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("DIRECTION_D_V2_BAKE_QA", json.dumps({"failures": report["failures"], "images": len(report["images"]), "coves": len(coves)}))
if report["failures"]: raise RuntimeError("; ".join(report["failures"]))
