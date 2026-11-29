"""Full physical Direction-D v2 bake, isolated from v1.

The 25cm profile samples are for runtime lookup. Blender receives four
continuous diffuser meshes with linearly interpolated vertex emission.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import runpy
import time
from pathlib import Path

import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
REPO = HERE.parents[4]
ART = EXPERIMENT / "art" / "final"
OUT = HERE / "lighting"
BLEND_OUT = HERE / "room1_direction_d_whole_v2.blend"
V1_SCRIPT = REPO / "docs/art/experiments/room1_direction_d_whole_v1/bake/bake_direction_d.py"
LAMP_MAP = HERE / "lamp_segments.json"
BASE_STRENGTH = 20.0
X0, X1, Z_REAR, Z_FRONT = .205, 20.795, -9.295, -.205
LONG, SHORT = X1 - X0, Z_FRONT - Z_REAR
PERIMETER = 2.0 * (LONG + SHORT)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require_art() -> None:
    fixed = [ART / "floor.png", ART / "wall_left.png", ART / "wall_right.png",
             ART / "wall_front.png", ART / "wall_rear.png", ART / "door_front.png"]
    pods = [ART / "pods" / f"P{index:02d}_{role}.png"
            for index in range(1, 21) for role in ("lid", "shell_side", "shell_end")]
    special = [ART / "P12_lid_interior.png", ART / "P12_lid_backing.png",
               ART / "P12_lid_window_seal.png", ART / "P12_lid_window_frame.png"]
    missing = [path for path in fixed + pods + special if not path.is_file()]
    if missing:
        raise RuntimeError("Direction-D v2 final art is incomplete: " + ", ".join(str(p.relative_to(REPO)) for p in missing))


def scale_at_loop(s: float) -> float:
    s %= PERIMETER
    wrap = lambda value, centre: (value - centre + PERIMETER / 2.0) % PERIMETER - PERIMETER / 2.0
    value = (.52 + .085 * math.cos(2 * math.pi * (s / PERIMETER - .18))
             + .055 * math.cos(4 * math.pi * (s / PERIMETER + .07))
             + .28 * math.exp(-((wrap(s, 3.32) / 1.45) ** 2))
             + .24 * math.exp(-((wrap(s, 10.295) / 1.70) ** 2)))
    return max(.35, min(1.0, value))


def local_point(wall: str, local: float) -> tuple[float, float]:
    if wall == "rear": return X0 + local, -Z_REAR
    if wall == "front": return X1 - local, -Z_FRONT
    if wall == "left": return X0, local
    return X1, local


def profile_material(name: str) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (.72, .85, .84, 1.0)
    attribute = nodes.new("ShaderNodeVertexColor")
    attribute.layer_name = "LampProfile"
    multiply = nodes.new("ShaderNodeMath")
    multiply.operation = "MULTIPLY"
    multiply.inputs[1].default_value = BASE_STRENGTH
    material.node_tree.links.new(attribute.outputs["Color"], multiply.inputs[0])
    material.node_tree.links.new(multiply.outputs[0], emission.inputs["Strength"])
    material.node_tree.links.new(emission.outputs[0], out.inputs["Surface"])
    return material


def add_continuous_coves(scene: bpy.types.Scene, lamp: dict) -> None:
    """One interpolated cove per wall; sampled records never become seams."""
    by_wall = {wall: [] for wall in ("rear", "front", "left", "right")}
    for row in lamp["segments"]:
        by_wall[row["wall"]].append(row)
    source_names = {"rear": "ContinuousRibbon_1", "front": "ContinuousRibbon_0",
                    "left": "ContinuousRibbon_2", "right": "ContinuousRibbon_3"}
    cove = {
        "front": ((.38, .27), (0, 1, -1)), "rear": ((9.12, 9.23), (0, -1, -1)),
        "left": ((.38, .27), (1, 0, -1)), "right": ((20.62, 20.73), (-1, 0, -1)),
    }
    for wall, rows in by_wall.items():
        rows.sort(key=lambda row: row["loop_from_m"])
        source = bpy.data.objects.get(source_names[wall])
        if source is None:
            raise RuntimeError("missing r9 lamp ribbon: " + source_names[wall])
        source.hide_render = True
        locals_ = [float(rows[0]["local_center_m"]) - float(rows[0]["length"]) / 2]
        locals_ += [float(row["local_center_m"]) + float(row["length"]) / 2 for row in rows]
        loops = [float(rows[0]["loop_from_m"])] + [float(row["loop_to_m"]) for row in rows]
        a, b = cove[wall][0]
        vertices = []
        for local in locals_:
            x, y = local_point(wall, local)
            if wall in ("front", "rear"):
                vertices += [(x, a, 3.1625), (x, b, 2.9375)]
            else:
                vertices += [(a, y, 3.1625), (b, y, 2.9375)]
        faces = [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(len(locals_) - 1)]
        mesh = bpy.data.meshes.new("DirectionDV2_CoveMesh_" + wall)
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        desired = cove[wall][1]
        if sum(mesh.polygons[0].normal[i] * desired[i] for i in range(3)) < 0:
            mesh.clear_geometry()
            mesh.from_pydata(vertices, [], [(a0, d0, c0, b0) for a0, b0, c0, d0 in faces])
            mesh.update()
        color = mesh.color_attributes.new(name="LampProfile", type="FLOAT_COLOR", domain="CORNER")
        scales = [scale_at_loop(value) for value in loops]
        for loop in mesh.loops:
            value = scales[loop.vertex_index // 2]
            color.data[loop.index].color = (value, value, value, 1.0)
        obj = bpy.data.objects.new("DirectionDV2_ContinuousCove_" + wall, mesh)
        scene.collection.objects.link(obj)
        mesh.materials.append(profile_material(obj.name + "_Emitter"))
        obj["profile_source"] = str(LAMP_MAP.relative_to(REPO)).replace("\\", "/")
        obj["profile_interpolation"] = "LampProfile vertex colour linearly interpolated along wall"
        obj["station_count"] = len(locals_)


def install_p12_active_lid_binder(r19: dict) -> None:
    """Patch only P12's separately named moving-lid nodes before UV joining."""
    rg = r19["build_endpoint"].__globals__
    special = {
        "PodLidInterior": ("lid_interior", ART / "P12_lid_interior.png"),
        "PodLidBacking": ("lid_backing", ART / "P12_lid_backing.png"),
        "PodWindowSeal": ("lid_window_seal", ART / "P12_lid_window_seal.png"),
        "PodWindowFrame": ("lid_window_frame", ART / "P12_lid_window_frame.png"),
    }
    source_file = rg["add_pod"].__code__.co_filename
    source = Path(source_file).read_text(encoding="utf-8")
    start = source.index("def add_pod(")
    end = source.index("\ndef configure_cycles", start)
    source = source[start:end]
    source = source.replace(
        'for obj in imported:\n        names =',
        'for obj in imported:\n        original_object_name = obj.name.rsplit(".", 1)[0] if obj.name.rsplit(".", 1)[-1].isdigit() else obj.name\n        original_object_name = original_object_name.removeprefix("BakeV8_")\n        names =')
    source = source.replace(
        'role = ROLE_FROM_MATERIAL.get(material_key)\n            if not role:',
        'role = ROLE_FROM_MATERIAL.get(material_key)\n            special_item = P12_ACTIVE_LID.get(original_object_name) if pod_id == "P12" else None\n            if special_item:\n                role, special_path = special_item\n            if not role:')
    source = source.replace(
        'color_rel = entry["bake_color_maps"][role]\n            set_image_nodes(material, image(REPO / color_rel), "UV_GODOT_0")',
        'color_path = special_path if special_item else REPO / entry["bake_color_maps"][role]\n            set_image_nodes(material, image(color_path), "UV_GODOT_0")')
    source = source.replace(
        'expected_roles = {"lid", "shell_side", "shell_end", "interior", "mattress", "section"}',
        'expected_roles = {"lid", "shell_side", "shell_end", "interior", "mattress", "section"}\n    if pod_id == "P12":\n        expected_roles.update(role for role, path in P12_ACTIVE_LID.values())')
    rg["P12_ACTIVE_LID"] = special
    exec(compile(source, source_file + ":direction_d_v2", "exec"), rg)


def load_helpers() -> tuple[dict, dict]:
    """Reuse v1's vetted UV/denoise receiver code, redirected into v2 only."""
    helpers = runpy.run_path(str(V1_SCRIPT), run_name="direction_d_v2_retained_helpers")
    g = helpers["main"].__globals__
    g.update({"HERE": HERE, "EXPERIMENT": EXPERIMENT, "ART": ART, "OUT": OUT,
              "BLEND_OUT": BLEND_OUT, "LAMP_MAP": LAMP_MAP})
    old_loader = g["load_r19_scope"]
    def loader():
        r19 = old_loader()
        rg = r19["build_endpoint"].__globals__
        base_configure = r19["configure_cycles"]
        def configure_v2():
            scene = base_configure()
            scene.cycles.samples = int(os.environ.get("DIRECTION_D_V2_SAMPLES", "1024"))
            scene["direction_d_v2_light_contract"] = "Four 22.5cm continuous cove diffusers use lamp_segments.json; no point or spot lights."
            return scene
        rg["configure_cycles"] = configure_v2
        r19["configure_cycles"] = configure_v2
        install_p12_active_lid_binder(r19)
        return r19
    g["load_r19_scope"] = loader
    g["split_continuous_ribbon"] = add_continuous_coves
    return helpers, g


def main() -> None:
    require_art()
    if not LAMP_MAP.is_file():
        raise RuntimeError("Run build_lamp_profile.py first")
    OUT.mkdir(parents=True, exist_ok=True)
    if any(OUT.glob("*.exr")):
        raise RuntimeError("Move the previous lighting directory aside before a full bake; cached receivers may use earlier materials.")
    helpers, g = load_helpers()
    layout = g["make_bake_layout"]()
    lamp = json.loads(LAMP_MAP.read_text(encoding="utf-8"))
    started = time.monotonic()
    r19_closed = g["load_r19_scope"]()
    closed = g["bake_endpoint"](r19_closed, "closed", True, lamp)
    r19_open = g["load_r19_scope"]()
    opened = g["bake_endpoint"](r19_open, "open", False, lamp)
    manifest = {
        "schema": "room1-direction-d-whole-v2-bake",
        "samples": int(os.environ.get("DIRECTION_D_V2_SAMPLES", "1024")),
        "light_source": lamp, "endpoints": {"closed": closed, "open": opened},
        "inputs": {str(LAMP_MAP.relative_to(REPO)): digest(LAMP_MAP)},
        "art_inputs": {str(path.relative_to(REPO)): digest(path) for path in sorted(ART.rglob("*.png"))},
        "elapsed_seconds": time.monotonic() - started, "pod_count": len(layout["pods"]),
    }
    (HERE / "bake_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DIRECTION_D_V2_BAKE_COMPLETE", json.dumps(manifest, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
