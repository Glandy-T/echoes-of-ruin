"""Read-back QA for v4's fresh UV2-compatible bake."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
OUT = HERE / "lighting"
BLEND = HERE / "room1_direction_d_whole_v4.blend"
LAMP = HERE / "lamp_segments.json"
MANIFEST = HERE / "bake_manifest.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_exr(path: Path):
    image = bpy.data.images.load(str(path), check_existing=False)
    values = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(values)
    size = list(image.size)
    bpy.data.images.remove(image)
    return size, values.reshape(-1, 4)[:, :3]


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    lamp = json.loads(LAMP.read_text(encoding="utf-8"))
    report = {"schema": "room1-direction-d-whole-v4-lightmap-qa", "lamp_sha256": sha(LAMP), "checks": {}, "images": [], "failures": []}
    scales = [float(row["scale"]) for row in lamp["segments"]]
    report["checks"]["profile"] = {"records": len(lamp["segments"]), "range": [min(scales), max(scales)],
                                   "no_zero": all(scale > 0.0 for scale in scales), "schema": lamp["schema"]}
    if min(scales) < float(lamp["minimum_scale"]) or max(scales) > float(lamp["maximum_scale"]):
        report["failures"].append("lamp scale outside declared range")
    if not all(scale > 0.0 for scale in scales):
        report["failures"].append("zero-output lamp segment")
    coves = sorted((obj for obj in bpy.data.objects if obj.name.startswith("DirectionDV2_ContinuousCove_")), key=lambda item: item.name)
    report["checks"]["continuous_cove_count"] = len(coves)
    if len(coves) != 4:
        report["failures"].append("expected four continuous cove emitters")
    report["checks"]["legacy_ribbons_hidden"] = sorted(obj.name for obj in bpy.data.objects if obj.name.startswith("ContinuousRibbon_") and obj.hide_render)
    if len(report["checks"]["legacy_ribbons_hidden"]) != 4:
        report["failures"].append("legacy ribbons are not all hidden")
    source_images = [image for image in bpy.data.images if image.source == "FILE"]
    packed_sources = [image.name for image in source_images if image.packed_file is not None]
    missing_packs = [image.name for image in source_images if image.packed_file is None and image.filepath and not image.name.endswith("_Irradiance")]
    report["checks"]["packed_source_images"] = len(packed_sources)
    report["checks"]["unpacked_source_images"] = missing_packs
    if missing_packs:
        report["failures"].append("blend has unpacked external source images")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    endpoints = manifest.get("endpoints", {})
    closed, opened = endpoints.get("closed", {}), endpoints.get("open", {})
    open_p12 = opened.get("uv2_audit_per_receiver", {}).get("P12", {})
    endpoint_jobs = {job["name"]: job for endpoint in (closed, opened) for job in endpoint.get("jobs", [])}
    endpoint_check = {
        "closed_shell_uv2_hash": closed.get("shell_uv2_hash"),
        "open_shell_uv2_hash": opened.get("shell_uv2_hash"),
        "shell_layout_same_between_closed_open": closed.get("shell_uv2_hash") == opened.get("shell_uv2_hash"),
        "p12_open_uv2_audit": open_p12,
        "p12_open_uv2_clean": not any(open_p12.get(key, 0) for key in ("uv_degenerate_triangle_count", "out_of_atlas_vertex_count", "positive_area_overlap_count")),
        "receiver_margin_px": {name: job.get("margin_px") for name, job in endpoint_jobs.items()},
        "door_closed_present": "door_closed" in endpoint_jobs,
        "door_open_present": "door_open" in endpoint_jobs,
    }
    report["checks"]["endpoint_uv2_and_margin_contract"] = endpoint_check
    if not endpoint_check["shell_layout_same_between_closed_open"]:
        report["failures"].append("closed/open shell UV2 layout hash differs")
    if not endpoint_check["p12_open_uv2_clean"]:
        report["failures"].append("P12 open UV2 audit failed")
    if not endpoint_check["door_closed_present"] or not endpoint_check["door_open_present"]:
        report["failures"].append("door endpoint lightmaps missing from bake manifest")
    if any(value is None or value < 4 for value in endpoint_check["receiver_margin_px"].values()):
        report["failures"].append("receiver bake margin below 4px")
    names = ["room_closed", "room_open", "door_closed", "door_open", "P12_open"] + [f"P{i:02d}_closed" for i in range(1, 21)]
    for name in names:
        raw, final = OUT / f"{name}_raw.exr", OUT / f"{name}.exr"
        if not raw.is_file() or not final.is_file():
            report["failures"].append("missing raw/final EXR pair: " + name)
            continue
        size, values = read_exr(final)
        record = {"name": name, "size": size, "raw_sha256": sha(raw), "final_sha256": sha(final),
                  "raw_final_differ": sha(raw) != sha(final), "finite": bool(np.isfinite(values).all()),
                  "rgb_range": [float(values.min()), float(values.max())], "rgb_stddev": float(values.std())}
        report["images"].append(record)
        if not record["finite"] or record["rgb_range"][1] <= 0.0 or record["rgb_stddev"] <= 1e-6:
            report["failures"].append("invalid irradiance distribution: " + name)
    receivers = sorted((obj for obj in bpy.data.objects if re.fullmatch(r"R19_P\d\d_closed_receiver", obj.name)), key=lambda item: item.name)
    shell = bpy.data.objects.get("R19_shell_receiver")
    audit_scope: dict = {}
    audit_path = REPO / "scripts/dev/room1_uv2_audit.py"
    exec(compile(audit_path.read_text(encoding="utf-8"), str(audit_path), "exec"), audit_scope)
    audit = audit_scope["audit_uv2_layout"]
    pod_uv = {obj.name: audit([obj]) for obj in receivers}
    shell_uv = audit([shell]) if shell else {"error": "missing shell receiver"}
    report["checks"]["uv2_closed_per_pod"] = pod_uv
    report["checks"]["uv2_shell"] = shell_uv
    for name, row in {**pod_uv, "shell": shell_uv}.items():
        if row.get("uv_degenerate_triangle_count") or row.get("out_of_atlas_vertex_count") or row.get("positive_area_overlap_count"):
            report["failures"].append("UV2 audit failed: " + name)
    (HERE / "bake_check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DIRECTION_D_V4_BAKE_QA", json.dumps({"failures": report["failures"], "images": len(report["images"]), "coves": len(coves)}))
    if report["failures"]:
        raise RuntimeError("; ".join(report["failures"]))


if __name__ == "__main__":
    main()
