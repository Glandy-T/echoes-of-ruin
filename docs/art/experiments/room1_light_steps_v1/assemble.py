"""Assemble native Godot captures; the PNGs are the colour reference."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"
GRADES = ("A", "B", "C")
LABELS = ("A  /  continuous", "B  /  5 levels", "C  /  7 levels")
LUMA = np.array([0.2126, 0.7152, 0.0722])
CROP = (285, 0, 985, 545)
MOTION_CROP = (375, 115, 925, 570)
REGIONS = {
    "frame": (0, 0, 1280, 720),
    "wall_panel": (405, 68, 505, 258),
    "floor_near_feet": (555, 463, 610, 518),
    "p15_lid": (680, 315, 710, 327),
}


def load(path):
    with Image.open(path) as im:
        assert im.size == (1280, 720), path
        return im.convert("RGB")


def row(images, labels=False):
    w, h = images[0].size
    header = 19 if labels else 0
    result = Image.new("RGB", (w*len(images), h+header), (15, 20, 20))
    for i, image in enumerate(images):
        result.paste(image, (w*i, header))
        if labels:
            ImageDraw.Draw(result).text((w*i+6, 3), LABELS[i], fill=(223, 227, 220))
    return result


def gif_frames(sequence, palette):
    # Resolve the exact sRGB nearest neighbour once per observed colour.
    # Dark adjacent steps can sit inside the same coarse RGB lookup bin.
    colours = np.array(palette.getpalette(), dtype=np.int32).reshape(-1, 3)
    lookup = np.full(1 << 24, -1, dtype=np.int16)
    result = []
    squared_error = 0.0
    for frame in sequence:
        rgb = np.asarray(frame).astype(np.int32)
        codes = rgb[:,:,0] * 65536 + rgb[:,:,1] * 256 + rgb[:,:,2]
        missing = np.unique(codes[lookup[codes] < 0])
        for group in np.array_split(missing, max(1, (len(missing)+511)//512)):
            entries = np.column_stack((group >> 16, (group >> 8) & 255, group & 255))
            distances = np.sum((entries[:,None] - colours[None,:])**2, axis=2)
            lookup[group] = distances.argmin(axis=1)
        indices = lookup[codes]
        squared_error += float(((rgb-colours[indices])**2).mean())
        indexed = Image.frombytes("P", frame.size, indices.astype(np.uint8).tobytes())
        indexed.putpalette(palette.getpalette())
        result.append(indexed)
    return result, (squared_error / len(sequence))**0.5


def build(frame_dir, fps):
    stills = [load(EVIDENCE / f"{grade}.png") for grade in GRADES]
    row(stills).save(EVIDENCE / "room_ABC.png")
    detail = [frame.crop(CROP).resize((1400, 1090), Image.Resampling.NEAREST) for frame in stills]
    row(detail).save(EVIDENCE / "detail_ABC_2x.png")
    paths = [sorted((frame_dir / grade).glob("*.png")) for grade in GRADES]
    assert len(paths[0]) >= 24
    assert all([p.name for p in fs] == [p.name for p in paths[0]] for fs in paths)
    sequence = [row([load(p).crop(MOTION_CROP) for p in triple], labels=True)
                for triple in zip(*paths)]
    # A shared palette, trained on all three grades over the full walk, avoids
    # frame-specific palette flicker. Disable dithering to keep pixel clusters.
    samples = [frame.resize((206, 59), Image.Resampling.NEAREST) for frame in sequence]
    swatch = Image.new("RGB", (206, 59 * len(samples)))
    for i, sample in enumerate(samples):
        swatch.paste(sample, (0, 59 * i))
    palette = swatch.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    indexed, gif_rmse = gif_frames(sequence, palette)
    times = [10*(round((i+1)*100/fps) - round(i*100/fps)) for i in range(len(sequence))]
    indexed[0].save(EVIDENCE / "walk_ABC.gif", save_all=True, append_images=indexed[1:],
                    duration=times, disposal=1, optimize=False, loop=0)
    report = {"fps": fps, "frames": len(times), "seconds": sum(times)/1000,
              "gif_crop_xyxy": MOTION_CROP, "static_crop_xyxy": CROP,
              "gif_srgb_code_rmse": round(gif_rmse, 3), "brightness": {}}
    for name, box in REGIONS.items():
        values = [np.asarray(im.crop(box)).astype(float) @ LUMA for im in stills]
        report["brightness"][name] = {
            "xyxy": box,
            "mean_Yprime_0_255": dict(zip(GRADES, [round(float(v.mean()), 3) for v in values])),
            "mean_abs_change_from_A": dict(zip(GRADES, [round(float(np.abs(v-values[0]).mean()), 3) for v in values])),
        }
    for i, label in enumerate(("AB", "BC")):
        diff = np.any(np.asarray(stills[i]) != np.asarray(stills[i+1]), axis=2)
        assert diff.sum() > 100, f"{label} fell back to same shader"
        report[label + "_changed_screen_pixels"] = int(diff.sum())
    old = load(ROOT.parent / "room1_style_unify_sample_v1/evidence/game_overview_style_stand.png")
    report["A_vs_v1_changed_pixels"] = int(np.any(np.asarray(old) != np.asarray(stills[0]), axis=2).sum())
    records = json.loads((EVIDENCE / "capture_record.json").read_text(encoding="utf-8"))
    for kind in ["camera_position", "camera_basis", "player_position"]:
        baseline = records["stills"]["A"][kind]
        for grade in ("B", "C"):
            assert np.allclose(records["stills"][grade][kind], baseline, atol=1e-5)
            base_walk = [f[kind] for f in records["walks"]["A"]]
            candidate_walk = [f[kind] for f in records["walks"][grade]]
            assert np.allclose(candidate_walk, base_walk, rtol=0, atol=1e-5), (kind, grade)
    # The door, other pods and the rest of the shell are outside these review
    # receivers. This image-space guard checks both sides of the room.
    for grade, candidate in zip(GRADES[1:], stills[1:]):
        changed = np.any(np.asarray(stills[0]) != np.asarray(candidate), axis=2)
        report[grade + "_outside_left_and_right_180px"] = int(changed[:, :180].sum() + changed[:, -180:].sum())
    report["fixed_world_probes"] = {}
    for surface in ["wall", "floor", "path_floor", "p15_front"]:
        series = {}
        for grade, frame_paths in zip(GRADES, paths):
            track = records["walks"][grade]
            assert len(track) == len(frame_paths)
            levels = []
            for sample, path in zip(track, frame_paths):
                x, y = np.rint(sample[surface + "_screen_xy"]).astype(int)
                assert 1 <= x < 1279 and 1 <= y < 719
                roi = load(path).crop((x-1, y-1, x+2, y+2))
                levels.append(float(np.median(np.asarray(roi) @ LUMA)))
            series[grade] = np.asarray(levels)
        report["fixed_world_probes"][surface] = {
            grade: {
                "median_Yprime_over_time": [round(v, 2) for v in levels],
                "max_adjacent_change": round(float(np.max(np.abs(np.diff(levels)))), 2),
                "max_adjacent_change_above_baseline": round(float(np.max(np.abs(np.diff(levels-series["A"])))), 2),
            } for grade, levels in series.items()
        }
    (ROOT / "measurements.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("--fps", type=float, required=True)
    args = parser.parse_args()
    build(args.frames, args.fps)
