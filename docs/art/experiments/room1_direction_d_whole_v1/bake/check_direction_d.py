"""Read-back QA for the Direction-D Room 1 bake. Run in Blender background."""
from pathlib import Path
import hashlib
import json
import re

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
OUT = HERE / "lighting"
BLEND = HERE / "room1_direction_d_whole_v1.blend"
LAMP = HERE / "lamp_segments.json"
MANIFEST = HERE / "bake_manifest.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_exr(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    values = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(values)
    return image.size[:], values.reshape(-1, 4)[:, :3]


bpy.ops.wm.open_mainfile(filepath=str(BLEND))
lamp = json.loads(LAMP.read_text(encoding="utf-8"))
expected_coves = len(lamp["segments"])
coves = sorted((obj for obj in bpy.data.objects if obj.name.startswith("DirectionD_Cove_")), key=lambda obj: obj.name)
receivers = sorted((obj for obj in bpy.data.objects if re.fullmatch(r"R19_P\d\d_closed_receiver", obj.name)), key=lambda obj: obj.name)
shell = bpy.data.objects.get("R19_shell_receiver")

report = {"schema": "room1-direction-d-whole-v1-lightmap-qa", "source": str(BLEND.relative_to(REPO)),
          "lamp_manifest_sha256": sha(LAMP), "checks": {}, "images": [], "failures": []}
report["checks"]["closed_receiver_count"] = len(receivers)
report["checks"]["cove_count"] = len(coves)
report["checks"]["hidden_legacy_ribbons"] = sorted(obj.name for obj in bpy.data.objects if obj.name.startswith("ContinuousRibbon_") and obj.hide_render)
if len(receivers) != 20: report["failures"].append("expected 20 closed pod receivers")
if len(coves) != expected_coves: report["failures"].append("cove count does not match lamp manifest")
if len(report["checks"]["hidden_legacy_ribbons"]) != 4: report["failures"].append("legacy ribbon geometry was not fully replaced")

geometry = []
for cove in coves:
    points = [cove.matrix_world @ vertex.co for vertex in cove.data.vertices]
    span_z = max(point.z for point in points) - min(point.z for point in points)
    normal = cove.data.polygons[0].normal
    geometry.append({"name": cove.name, "z_span_m": round(span_z, 6), "normal": [round(float(v), 6) for v in normal]})
    if abs(span_z - 0.225) > 0.0001: report["failures"].append(cove.name + " is not a 22.5cm diffuser")
report["checks"]["cove_geometry"] = geometry

names = ["room_closed", "room_open", "door_closed", "door_open", "P12_open"] + [f"P{index:02d}_closed" for index in range(1, 21)]
for name in names:
    raw, final = OUT / f"{name}_raw.exr", OUT / f"{name}.exr"
    if not raw.is_file() or not final.is_file():
        report["failures"].append("missing HDR pair: " + name)
        continue
    size, values = read_exr(final)
    finite = bool(np.isfinite(values).all())
    row = {"name": name, "size": list(size), "raw_sha256": sha(raw), "final_sha256": sha(final),
           "raw_final_differ": sha(raw) != sha(final), "finite": finite,
           "rgb_range": [float(values.min()), float(values.max())], "rgb_stddev": float(values.std())}
    report["images"].append(row)
    if not finite or values.max() <= 0.0 or values.std() <= 1.0e-6:
        report["failures"].append("invalid irradiance distribution: " + name)

audit_ns = {}
exec(compile((REPO / "scripts/dev/room1_uv2_audit.py").read_text(encoding="utf-8"), "room1_uv2_audit.py", "exec"), audit_ns)
audit_one = audit_ns["audit_uv2_layout"]
# Pod maps are distinct 1024px atlases. Cross-pod overlap is therefore normal
# and must never be fed to a single combined audit.
pod_audits = {obj.name: audit_one([obj]) for obj in receivers}
shell_audit = audit_one([shell]) if shell else {"error": "missing shell receiver"}
report["checks"]["uv2_closed_per_pod"] = pod_audits
report["checks"]["uv2_shell"] = shell_audit
for name, row in {**pod_audits, "shell": shell_audit}.items():
    if row.get("uv_degenerate_triangle_count") or row.get("out_of_atlas_vertex_count") or row.get("positive_area_overlap_count"):
        report["failures"].append("UV2 audit failed: " + name)
if MANIFEST.is_file():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    report["checks"]["open_endpoint_uv2_from_bake"] = manifest["endpoints"]["open"]["uv2_audit_per_receiver"].get("P12")

(HERE / "bake_check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("DIRECTION_D_BAKE_QA", json.dumps({"failures": report["failures"], "images": len(report["images"]), "coves": len(coves)}, ensure_ascii=False))
if report["failures"]:
    raise RuntimeError("; ".join(report["failures"]))
