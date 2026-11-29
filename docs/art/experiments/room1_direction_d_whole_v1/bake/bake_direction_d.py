"""Room 1 direction-D bake with retained continuous recessed strip geometry.

This is derived from the checked r19 pipeline.  It creates a fresh Blender
source and every HDR map in this experiment only.  It does not alter r19 or
any frozen runtime asset.
"""
from pathlib import Path
import hashlib
import json
import os
import runpy
import subprocess
import time

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
REPO = HERE.parents[4]
ART = EXPERIMENT / "art" / "final"
OUT = HERE / "lighting"
BLEND_OUT = HERE / "room1_direction_d_whole_v1.blend"
R19_SOURCE = REPO / "docs/art/experiments/room1_complete_r19/source/bake_room1_complete_r19.py"
LAYOUT_SOURCE = REPO / "docs/art/experiments/room1_complete_r19/source/layout_before.json"
LAMP_MAP = HERE / "lamp_segments.json"
R9_BLOB = "4deb610a6588ef1fec01ad2def1ebdbdeb323cea"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require_art():
    fixed = [ART / "floor.png", ART / "wall_left.png", ART / "wall_right.png",
             ART / "wall_front.png", ART / "wall_rear.png", ART / "door_front.png"]
    missing = [path for path in fixed if not path.is_file()]
    for number in range(1, 21):
        missing.extend(path for path in (ART / "pods" / f"P{number:02d}_{role}.png" for role in ("lid", "shell_side", "shell_end")) if not path.is_file())
    if missing:
        raise RuntimeError("Direction-D art is not ready: " + ", ".join(str(path.relative_to(REPO)) for path in missing))


def load_r19_scope():
    # Load helpers without executing r19 main(), then redirect every output and
    # replace only source paths whose visual treatment is in scope this round.
    scope = runpy.run_path(str(R19_SOURCE), run_name="direction_d_r19_helpers")
    # runpy returns a shallow copy on this Blender/Python combination. The
    # functions retain their original globals mapping, so redirect that map
    # explicitly instead of assuming assignments to `scope` mutate it.
    runtime_globals = scope["build_endpoint"].__globals__
    redirects = {
        "OUT": OUT,
        "BLEND_OUT": BLEND_OUT,
        "ROOM": resolve_r9_source(),
        "LAYOUT_PATH": HERE / "bake_layout.json",
        "DOOR_PIXELS": ART / "door_front.png",
    }
    runtime_globals.update(redirects)
    runtime_globals["SHELL_TEX"] = {
        "Bake_Shell_Floor_continuous_no_tile_seams": ART / "floor.png",
        "Bake_Shell_Wall_left": ART / "wall_left.png",
        "Bake_Shell_Wall_right": ART / "wall_right.png",
        "Bake_Shell_Wall_front": ART / "wall_front.png",
        "Bake_Shell_Wall_rear_left": ART / "wall_rear.png",
        "Bake_Shell_Wall_rear_right": ART / "wall_rear.png",
        "Bake_Shell_Wall_rear_door_header": ART / "wall_rear.png",
    }
    original_configure = scope["configure_cycles"]

    def configure_direction_d_cycles():
        scene = original_configure()
        scene.cycles.samples = int(os.environ.get("DIRECTION_D_SAMPLES", "1024"))
        scene.cycles.use_denoising = False
        scene["direction_d_light_contract"] = "Continuous 22.5cm lamp strips segmented by lamp_segments.json; no point or spot lights."
        return scene

    runtime_globals["configure_cycles"] = configure_direction_d_cycles
    scope["configure_cycles"] = configure_direction_d_cycles
    return scope


def resolve_r9_source():
    """Prefer a checkout input, otherwise recreate the pinned sparse blob."""
    tracked = REPO / "docs/art/experiments/room1_floor_palette_r9/room1_floor_palette_r9_packed.blend"
    if tracked.is_file():
        return tracked
    rebuilt = HERE / "input" / "room1_floor_palette_r9_packed.blend"
    if not rebuilt.is_file():
        rebuilt.parent.mkdir(parents=True, exist_ok=True)
        with rebuilt.open("wb") as stream:
            subprocess.check_call(["git", "show", R9_BLOB], cwd=REPO, stdout=stream)
    return rebuilt


def make_bake_layout():
    layout = json.loads(LAYOUT_SOURCE.read_text(encoding="utf-8"))
    for pod in layout["pods"]:
        maps = pod["bake_color_maps"]
        for role in ("lid", "shell_side", "shell_end"):
            maps[role] = str((ART / "pods" / f"{pod['id']}_{role}.png").relative_to(REPO)).replace("\\", "/")
    destination = HERE / "bake_layout.json"
    destination.write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return layout


def materialize_segment_manifest():
    """Expand art's ordered lighting states into the bake/runtime world map."""
    art_segments = json.loads((EXPERIMENT / "art" / "lamp_segments.json").read_text(encoding="utf-8"))["segments"]
    scale = {"bright": 1.0, "dim": 0.30, "off": 0.0}
    expanded = []
    for row in art_segments:
        wall = row["wall"]
        low, high = (float(value) for value in row["physical_bounds_m"])
        center = (low + high) * 0.5
        if wall == "front": point = (center, 3.05, -0.205)
        elif wall == "rear": point = (center, 3.05, -9.295)
        elif wall == "left": point = (0.205, 3.05, -center)
        else: point = (20.795, 3.05, -center)
        state = row["emission"]
        expanded.append({"id": f"{wall}_{int(row['segment']) + 1:02d}", "wall": wall,
                         "index": int(row["segment"]), "axis": row["axis"], "from": low, "to": high,
                         "state": state, "power": 20.0 * scale[state], "center": point,
                         "length": high - low, "pixel_bounds": row["pixel_bounds"],
                         "lens_outer_rows": row["lens_outer_rows"], "emissive_core_rows": row["emissive_core_rows"]})
    document = {"schema": "room1-direction-d-continuous-ribbon-v2",
                "coordinate_space": "Godot world coordinates; y=3.05m inside the original continuous 22.5cm recessed ribbon channels.",
                "base_emission_strength": 20.0,
                "state_scales": scale, "segments": expanded,
                "logic": ["rear segment 02 contains P12 x=3.525m", "rear segment 05 contains the door header x=10.5m",
                          "P17 red display is self-emissive and is not a room-light source."]}
    LAMP_MAP.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return document


def split_continuous_ribbon(scene, lamp):
    """Keep the original four uninterrupted strip positions and split output only.

    Every copy retains the source ribbon's narrow 22.5cm geometric channel.  A
    copy receives an individual emission material with a documented residual
    power.  No light object, cone, or arbitrary spot source is introduced.
    """
    states = {(row["wall"], int(row["index"])): row for row in lamp["segments"]}
    for run, source_name in (("rear", "ContinuousRibbon_1"), ("front", "ContinuousRibbon_0"),
                             ("left", "ContinuousRibbon_2"), ("right", "ContinuousRibbon_3")):
        source = bpy.data.objects.get(source_name)
        if source is None:
            raise RuntimeError("Missing r19 continuous ribbon: " + source_name)
        source.hide_render = True
        for index in sorted(index for wall, index in states if wall == run):
            record = states[(run, index)]
            start, end = float(record["from"]), float(record["to"])
            # A cove diffuser sits inside the original 22.5cm lamp channel.
            # It is angled down and into the room so the actual strip produces
            # local wall-wash arcs instead of a broad ceiling-plane gradient.
            top_z, bottom_z = 3.1625, 2.9375
            if run == "front":
                points = [(start, .38, top_z), (end, .38, top_z), (end, .27, bottom_z), (start, .27, bottom_z)]; desired = (0, 1, -1)
            elif run == "rear":
                points = [(start, 9.12, top_z), (end, 9.12, top_z), (end, 9.23, bottom_z), (start, 9.23, bottom_z)]; desired = (0, -1, -1)
            elif run == "left":
                points = [(.38, start, top_z), (.38, end, top_z), (.27, end, bottom_z), (.27, start, bottom_z)]; desired = (1, 0, -1)
            else:
                points = [(20.62, start, top_z), (20.62, end, top_z), (20.73, end, bottom_z), (20.73, start, bottom_z)]; desired = (-1, 0, -1)
            mesh = bpy.data.meshes.new("DirectionD_CoveMesh_" + run + "_" + str(index + 1))
            mesh.from_pydata(points, [], [(0, 1, 2, 3)])
            mesh.update()
            normal = mesh.polygons[0].normal
            if sum(normal[i] * desired[i] for i in range(3)) < 0:
                mesh.clear_geometry(); mesh.from_pydata(points, [], [(0, 3, 2, 1)]); mesh.update()
            duplicate = bpy.data.objects.new("DirectionD_Cove_" + run + "_" + str(index + 1), mesh)
            scene.collection.objects.link(duplicate)
            original_material = next((slot.material for slot in source.material_slots if slot.material), None)
            if original_material is None:
                raise RuntimeError("Ribbon has no emission material: " + source_name)
            material = original_material.copy()
            material.name = duplicate.name + "_Emitter"
            for node in material.node_tree.nodes:
                if node.type == "EMISSION" or node.bl_idname == "ShaderNodeEmission":
                    node.inputs["Strength"].default_value = float(record["power"])
            duplicate.data.materials.append(material)


def add_door_receiver(scope):
    """Bake a UV0-aligned proxy for the moving M05-L front panel."""
    mesh = bpy.data.meshes.new("DirectionD_DoorFrontReceiverMesh")
    width, height = 1.37, 2.30
    mesh.from_pydata([(-width/2, 0, -height/2), (width/2, 0, -height/2),
                      (width/2, 0, height/2), (-width/2, 0, height/2)], [], [(0, 1, 2, 3)])
    uv0 = mesh.uv_layers.new(name="UV_GODOT_0")
    uv2 = mesh.uv_layers.new(name="LightmapUV")
    for layer in (uv0, uv2):
        for polygon in mesh.polygons:
            # Face winding is inward (-Y). Keep UV0 upright relative to the
            # GLB panel so the top lightmap rows sample the top of the door.
            for loop_index, coordinate in zip(polygon.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
                layer.data[loop_index].uv = coordinate
    obj = bpy.data.objects.new("DirectionD_DoorFront_receiver", mesh)
    bpy.context.scene.collection.objects.link(obj)
    # Blender position uses the established r19 Godot to Blender conversion.
    # Place the inward (-Blender Y) receiver 6cm in front of the imported leaf.
    # This avoids baking the rear/non-visible door face or letting the door mesh
    # occlude its UV0-aligned proxy.
    obj.location = (10.5, 9.3625, 1.2)
    material = bpy.data.materials.new("DirectionD_DoorFront_BakeMaterial")
    material.use_nodes = True
    scope["set_image_nodes"](material, scope["image"](ART / "door_front.png"), "UV_GODOT_0")
    mesh.materials.append(material)
    return obj


def used_art_image_hashes():
    """Read back the images actually bound to the Blender materials."""
    rows = {}
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        for node in material.node_tree.nodes:
            if node.type != "TEX_IMAGE" or node.image is None or not node.image.filepath:
                continue
            path = Path(bpy.path.abspath(node.image.filepath)).resolve()
            try:
                relative = path.relative_to(ART)
            except ValueError:
                continue
            if path.is_file():
                rows[relative.as_posix()] = digest(path)
    return dict(sorted(rows.items()))


def audit_endpoint_uv(receivers, shell):
    """Each pod has an independent lightmap, so each gets its own UV audit."""
    audit_ns = runpy.run_path(str(REPO / "scripts/dev/room1_uv2_audit.py"))
    audit = audit_ns["audit_uv2_layout"]
    rows = {pod_id: audit([receiver]) for pod_id, receiver in sorted(receivers.items())}
    rows["shell"] = audit([shell])
    failures = []
    for name, row in rows.items():
        if row["uv_degenerate_triangle_count"] or row["out_of_atlas_vertex_count"] or row["positive_area_overlap_count"]:
            failures.append(name)
    if failures:
        raise RuntimeError("UV2 audit failed for " + ", ".join(failures))
    return rows


def bake_endpoint(scope, pose, include_closed_pods, lamp):
    receivers, shell, scene, mapping_hash, mapping_rows = scope["build_endpoint"](pose, save_blend=(pose == "closed"))
    split_continuous_ribbon(scene, lamp)
    if pose == "closed":
        # The inherited r19 helper saves before Direction-D inserts its cove
        # emitters. Save again so the editable source matches the actual bake.
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT), compress=True, check_existing=False)
        bpy.ops.file.make_paths_relative()
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT), compress=True, check_existing=False)
    uv_audit = audit_endpoint_uv(receivers, shell)
    jobs = [scope["bake_receiver"](shell, "room_" + pose, 2048)]
    if include_closed_pods:
        jobs.extend(scope["bake_receiver"](receivers[f"P{index:02d}"], f"P{index:02d}_closed", 1024) for index in range(1, 21))
    else:
        jobs.append(scope["bake_receiver"](receivers["P12"], "P12_open", 1024))
    door = add_door_receiver(scope)
    used = used_art_image_hashes()
    expected = {"floor.png", "wall_left.png", "wall_right.png", "wall_front.png", "wall_rear.png", "door_front.png"}
    expected.update(f"pods/P{number:02d}_{role}.png" for number in range(1, 21) for role in ("lid", "shell_side", "shell_end"))
    missing = sorted(expected.difference(used))
    if missing:
        raise RuntimeError("Bake scene did not bind Direction-D art: " + ", ".join(missing))
    jobs.append(scope["bake_receiver"](door, "door_" + pose, 512))
    return {"pose": pose, "shell_uv2_hash": mapping_hash,
            "shell_meshes": [row["name"] for row in mapping_rows], "jobs": jobs,
            "cycles_device": scene.cycles.device, "bound_art_sha256": used, "uv2_audit_per_receiver": uv_audit}


def main():
    require_art()
    OUT.mkdir(parents=True, exist_ok=True)
    layout = make_bake_layout()
    lamp = materialize_segment_manifest()
    scope = load_r19_scope()
    started = time.monotonic()
    report = {
        "schema": "room1-direction-d-whole-v1-bake",
        "samples": int(os.environ.get("DIRECTION_D_SAMPLES", "1024")),
        "light_source": json.loads(LAMP_MAP.read_text(encoding="utf-8")),
        "endpoints": {
            "closed": bake_endpoint(scope, "closed", True, lamp),
            "open": bake_endpoint(scope, "open", False, lamp),
        },
        "inputs": {str(path.relative_to(REPO)): digest(path) for path in [LAMP_MAP, LAYOUT_SOURCE]},
        "art_inputs": {str(path.relative_to(REPO)): digest(path) for path in sorted(ART.rglob("*.png"))},
        "elapsed_seconds": time.monotonic() - started,
        "pod_count": len(layout["pods"]),
    }
    (HERE / "bake_manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DIRECTION_D_BAKE_COMPLETE", json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
