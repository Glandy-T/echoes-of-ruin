"""Build the three native v2 comparison sheets and synchronized walking GIF."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"
GRADES = ("soft", "steps7", "bayer7")
LABELS = ("1 / soft baked light", "2 / static 7 steps", "3 / 7 steps + Bayer")
LUMA = np.array([0.2126, 0.7152, 0.0722])
CROP = (285, 0, 985, 545)
MOTION_CROP = (375, 115, 925, 570)
REGIONS = {"frame": (0, 0, 1280, 720), "wall_panel": (405, 68, 505, 258), "floor_near_feet": (555, 463, 610, 518), "p15_lid": (680, 315, 710, 327)}

def load(path):
    with Image.open(path) as image:
        assert image.size == (1280, 720), path
        return image.convert("RGB")

def row(images, labels=False):
    w, h = images[0].size
    head = 20 if labels else 0
    out = Image.new("RGB", (w * len(images), h + head), (13, 19, 20))
    draw = ImageDraw.Draw(out)
    for index, image in enumerate(images):
        out.paste(image, (w * index, head))
        if labels:
            draw.text((w * index + 6, 3), LABELS[index], fill=(223, 227, 220))
    return out

def shared_palette(sequence):
    swatches = [image.resize((206, 59), Image.Resampling.NEAREST) for image in sequence]
    sheet = Image.new("RGB", (206, 59 * len(swatches)))
    for y, image in enumerate(swatches):
        sheet.paste(image, (0, y * 59))
    return sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT)

def indexed_frames(sequence, palette):
    colors = np.array(palette.getpalette(), dtype=np.int32).reshape(-1, 3)
    lookup = np.full(1 << 24, -1, dtype=np.int16)
    frames = []
    for image in sequence:
        rgb = np.asarray(image, dtype=np.int32)
        code = rgb[:, :, 0] * 65536 + rgb[:, :, 1] * 256 + rgb[:, :, 2]
        missing = np.unique(code[lookup[code] < 0])
        for batch in np.array_split(missing, max(1, (len(missing) + 511) // 512)):
            entries = np.column_stack((batch >> 16, (batch >> 8) & 255, batch & 255))
            lookup[batch] = np.sum((entries[:, None] - colors[None, :]) ** 2, axis=2).argmin(axis=1)
        indexed = Image.frombytes("P", image.size, lookup[code].astype(np.uint8).tobytes())
        indexed.putpalette(palette.getpalette())
        frames.append(indexed)
    return frames

def build(frames_root, fps):
    stills = [load(EVIDENCE / (grade + ".png")) for grade in GRADES]
    row(stills).save(EVIDENCE / "room_123.png")
    row([image.crop(CROP).resize((1400, 1090), Image.Resampling.NEAREST) for image in stills]).save(EVIDENCE / "detail_123_2x.png")
    paths = [sorted((frames_root / grade).glob("*.png")) for grade in GRADES]
    assert len(paths[0]) == 24 and all([path.name for path in group] == [path.name for path in paths[0]] for group in paths)
    animation = [row([load(path).crop(MOTION_CROP) for path in group], True) for group in zip(*paths)]
    gif = indexed_frames(animation, shared_palette(animation))
    # GIF centiseconds cannot represent 1/12 exactly. Alternating 80/90 ms
    # keeps the two-second, 24-frame source duration instead of silently
    # truncating every frame to 80 ms.
    durations = [10 * (round((index + 1) * 100 / fps) - round(index * 100 / fps)) for index in range(len(gif))]
    gif[0].save(EVIDENCE / "walk_123.gif", save_all=True, append_images=gif[1:], duration=durations, disposal=1, optimize=False, loop=0)
    record = json.loads((EVIDENCE / "capture_record.json").read_text(encoding="utf-8"))
    assert record["keys"]["V_cycle_from_soft"] == [1, 2, 0]
    assert record["keys"]["U_to_frozen"] and record["keys"]["U_back_to_sample"] and record["keys"]["grade_after_U"] == 1
    assert record["keys"].get("frozen_matches_historic_baseline", False)
    for grade in GRADES:
        assert record["isolation"][grade + "_hidden_actor_receiver_bytes_identical"]
    result = {"fps": fps, "frames": len(gif), "seconds": sum(durations) / 1000, "isolation_hidden_actor_receiver_identical": dict.fromkeys(GRADES, True), "brightness": {}, "fixed_world_probes": {}, "probe_notes": {"wall": "Static receiver away from the actor.", "floor": "Static receiver away from the walk path.", "path_floor": "Walk-path receiver beside the feet. Its small change is the contact shadow edge.", "p15_front": "The actor sprite crosses this visible 3x3 screen sample. Its temporal values include foreground coverage and are not a receiver-light stability metric."}}
    for name, box in REGIONS.items():
        values = [np.asarray(image.crop(box), dtype=float) @ LUMA for image in stills]
        result["brightness"][name] = {"xyxy": box, "mean_Yprime_0_255": dict(zip(GRADES, [round(float(value.mean()), 3) for value in values]))}
    for left, right, label in zip(stills, stills[1:], ("soft_steps7", "steps7_bayer7")):
        changed = np.any(np.asarray(left) != np.asarray(right), axis=2)
        assert int(changed.sum()) > 100, label
        result[label + "_changed_screen_pixels"] = int(changed.sum())
    for probe in ("wall", "floor", "path_floor", "p15_front"):
        values = {}
        for grade, group in zip(GRADES, paths):
            samples = []
            for frame, metadata in zip(group, record["walks"][grade]):
                x, y = np.rint(metadata["probes"][probe + "_screen_xy"]).astype(int)
                samples.append(float(np.median(np.asarray(load(frame).crop((x - 1, y - 1, x + 2, y + 2))) @ LUMA)))
            values[grade] = samples
        result["fixed_world_probes"][probe] = {grade: {"median_Yprime_over_time": [round(value, 2) for value in series], "max_adjacent_change": round(float(np.max(np.abs(np.diff(series)))), 2)} for grade, series in values.items()}
    for field in ("camera_position", "camera_basis", "player_position"):
        baseline = [frame[field] for frame in record["walks"][GRADES[0]]]
        for grade in GRADES[1:]:
            assert np.allclose([frame[field] for frame in record["walks"][grade]], baseline, atol=1e-5), (field, grade)
    (ROOT / "measurements.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("frames", type=Path)
    parser.add_argument("--fps", type=float, required=True)
    args = parser.parse_args()
    build(args.frames, args.fps)
