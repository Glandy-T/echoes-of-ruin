"""Build the restrained B-path Pixelorama skeleton input for PixelLab.

The reference exposure stays untouched.  Every target keeps its x coordinates,
head, neck, hips, knees, and ankles.  The only motion is a one-pixel downward
settling of both shoulders and the hanging arm chains.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from copy import deepcopy
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parents[1]
POSE_LIBRARY = EXPERIMENTS / "protagonist_idle_pose_45_r1"
WALK_LIBRARY = EXPERIMENTS / "protagonist_walk_side_r3" / "cycle12"
REFERENCE = EXPERIMENTS / "protagonist_idle_45_breath_r3" / "45" / "01.png"
TEMPLATE = WALK_LIBRARY / "walk_44_input.pxo"

sys.path.insert(0, str(POSE_LIBRARY))
from pose import LOW_ARMS  # noqa: E402

spec = importlib.util.spec_from_file_location("walk_skeleton_source", WALK_LIBRARY / "prepare.py")
assert spec and spec.loader
walk_source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(walk_source)
CHAINS = walk_source.CHAINS
joints = walk_source.joints
read_layer = walk_source.read_layer

sys.path.insert(0, str(WALK_LIBRARY))
from api_input import keypoints  # noqa: E402

STATES = ("rest", "settle", "settle_hold", "recover")
MOVING = (
    "RIGHT SHOULDER", "RIGHT ELBOW", "RIGHT ARM",
    "LEFT SHOULDER", "LEFT ELBOW", "LEFT ARM",
)


def pose_at(state: str) -> dict[str, tuple[int, int]]:
    pose = {name: tuple(point) for name, point in LOW_ARMS.items()}
    if state in {"settle", "settle_hold"}:
        for name in MOVING:
            x, y = pose[name]
            pose[name] = (x, y + 1)
    return pose


def skeleton(pose: dict[str, tuple[int, int]], template: Image.Image) -> Image.Image:
    template_points, colours = joints(template)
    named_points = {
        entry["label"]: (int(entry["x"] * 128), int(entry["y"] * 128))
        for entry in keypoints(template)
    }
    colour_for_name = {
        name: next(colour for colour, point in template_points.items() if point == named_points[name])
        for name in LOW_ARMS
    }
    pose_for_colour = {colour_for_name[name]: point for name, point in pose.items()}
    output = Image.new("RGBA", template.size)
    draw = ImageDraw.Draw(output)
    for chain in CHAINS:
        for first, second in zip(chain, chain[1:]):
            draw.line([pose_for_colour[first], pose_for_colour[second]], fill=(*first, 255))
    for colour, (x, y) in pose_for_colour.items():
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            output.putpixel((x + dx, y + dy), (255, 255, 255, 255))
        output.putpixel((x, y), colours[colour])
    assert joints(output)[0] == pose_for_colour
    return output


def build() -> None:
    with ZipFile(TEMPLATE) as source:
        project = json.loads(source.read("data.json"))
        template = read_layer(source, project, 1, 2)

    poses = [pose_at(state) for state in STATES]
    reference = Image.open(REFERENCE).convert("RGBA")
    blank = Image.new("RGBA", reference.size)
    frames = [(reference, skeleton(poses[0], template))]
    frames.extend((blank, skeleton(pose, template)) for pose in poses)
    cel_model = project["frames"][0]["cels"][0]
    project.update(frames=[], current_frame=0, current_layer=0, fps=2)
    destination = HERE / "breath_input.pxo"

    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as output:
        output.writestr("mimetype", "application/x-pixelorama")
        output.writestr("preview.png", REFERENCE.read_bytes())
        for frame_number, layers in enumerate(frames, 1):
            cels = []
            for layer_number, image in enumerate(layers, 1):
                bounds = image.getbbox() or (0, 0, 1, 1)
                tile = image.crop(bounds)
                cel = deepcopy(cel_model)
                cel.update(image_size=f"Vector2i{tile.size}", offset=str(bounds[:2]), metadata={})
                cels.append(cel)
                prefix = f"image_data/frames/{frame_number}/"
                output.writestr(prefix + f"layer_{layer_number}", tile.tobytes())
                output.writestr(prefix + f"indices_layer_{layer_number}", bytes(1))
            project["frames"].append({"duration": 1, "metadata": {}, "cels": cels})
        output.writestr("data.json", json.dumps(project))

    with ZipFile(destination) as source:
        saved = json.loads(source.read("data.json"))
        assert len(saved["frames"]) == 5
        saved_poses = []
        for index in range(2, 6):
            saved_poses.append(joints(read_layer(source, saved, index, 2))[0])
        template_points = joints(template)[0]
        named_points = {
            entry["label"]: (int(entry["x"] * 128), int(entry["y"] * 128))
            for entry in keypoints(template)
        }
        colour_for_name = {
            name: next(colour for colour, point in template_points.items() if point == named_points[name])
            for name in LOW_ARMS
        }
        for state, expected, actual in zip(STATES, poses, saved_poses):
            for name, point in expected.items():
                colour = colour_for_name[name]
                assert actual[colour] == point, (state, name, actual[colour], point)
    report = {
        "reference": "../../protagonist_idle_45_breath_r3/45/01.png",
        "states": [{"name": state, "joints": pose} for state, pose in zip(STATES, poses)],
        "constraints": {
            "horizontal_joint_delta_px": 0,
            "maximum_vertical_joint_delta_px": 1,
            "fixed": ["head", "neck", "hips", "knees", "ankles"],
            "moving": list(MOVING),
        },
    }
    (HERE / "poses.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Verified", destination.name, "with", len(poses), "target skeleton exposures")


if __name__ == "__main__":
    build()
