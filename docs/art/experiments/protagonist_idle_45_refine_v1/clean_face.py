"""Layer local eyelid and mouth corrections over the retained Aseprite masters."""
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from build_eye_refine import ASEPRITE, PALETTE_SOURCES, PREVIOUS, reference_palette

ROOT = Path(__file__).resolve().parent
BEFORE = ROOT / "face_before"
LOOK = [f"look1_{i:02}" for i in range(1, 17)]
TOUCH = ["touch1_15", "touch1_13", "touch1_08"]
UNUSED = {"look1_05", "look1_11", "look1_13", "look1_15"}

# Half-open bands label both exposed eyes where visible, including pale outer corners.
EYES = dict(zip(LOOK + TOUCH, (
    (52, 14, 65, 20), (52, 14, 61, 19), (50, 14, 61, 19), (50, 14, 59, 19),
    (50, 14, 59, 19), (51, 14, 61, 19), (52, 14, 66, 20), (51, 14, 66, 20),
    (53, 14, 69, 20), (53, 15, 71, 21), (53, 15, 71, 21), (53, 14, 71, 21),
    (53, 14, 71, 21), (52, 15, 71, 21), (53, 14, 70, 21), (52, 14, 69, 20),
    (53, 15, 66, 21), (54, 19, 65, 24), (54, 18, 66, 24),
), strict=True))
SKIN = (229, 188, 152, 255)
SHADE = (197, 168, 145, 255)
SIDE = (153, 128, 123, 255)
EYE_DARK = (74, 85, 80, 255)
WARM_LID = (127, 107, 104, 255)
# Only the lower eyelid and the eye-facing edge of the fringe on the four
# reviewed poses. Keep the closed-eye posture and the original silhouette.
EYELID_SOFTENING = {
    "look1_08": {(58, 18): WARM_LID, (63, 18): EYE_DARK, (64, 18): WARM_LID},
    "look1_16": {(56, 18): WARM_LID, (60, 18): WARM_LID, (66, 17): EYE_DARK},
    "touch1_13": {(56, 22): WARM_LID, (60, 22): WARM_LID},
    "touch1_08": {(56, 22): WARM_LID, (60, 21): EYE_DARK, (61, 22): SIDE, (62, 22): WARM_LID},
}
# Rightward glance. Keep the darker brow and jaw, narrowing the wide warm-grey
# stripe on the exposed cheek. Ease into and out of the longer held drawing.
RIGHT_TURN_TONES = {
    "look1_09": {
        (67, 17): SIDE, (67, 18): SHADE, (67, 19): SHADE,
    },
    "look1_10": {
        (59, 19): (137, 118, 112, 255), (63, 18): WARM_LID, (67, 17): SIDE, (68, 17): WARM_LID, (69, 18): WARM_LID,
        (65, 18): SKIN, (65, 19): SKIN, (65, 20): SKIN, (65, 21): SKIN,
        (65, 22): SKIN, (65, 23): SKIN, (66, 23): SKIN,
        (67, 19): SHADE, (67, 20): SHADE, (68, 21): SIDE, (67, 23): SHADE,
    },
    "look1_12": {
        (69, 17): WARM_LID, (68, 18): SIDE, (68, 19): SHADE, (68, 20): SHADE,
    },
    "look1_14": {
        (63, 18): WARM_LID, (67, 17): SIDE, (68, 17): WARM_LID, (69, 18): WARM_LID,
        (65, 18): SKIN, (65, 19): SKIN, (65, 20): SKIN, (65, 21): SKIN,
        (65, 22): SKIN, (65, 23): SKIN, (66, 23): SKIN,
        (67, 19): SHADE, (67, 20): SHADE, (68, 21): SIDE,
    },
}

# Paint only marks isolated on an otherwise continuous skin plane; follow the
# adjoining cheek's tone on the turned face. Connected jaw shadows stay intact.
MOUTHS = {
    "look1_01": {(57, 22): SKIN},
    "look1_08": {(60, 22): SKIN, (61, 22): SKIN},
    "look1_09": {(62, 22): SKIN, (63, 22): SKIN},
    "look1_10": {(65, 22): SHADE, (66, 22): SHADE, (66, 23): SHADE},
    "look1_11": {(66, 22): SKIN, (67, 22): SKIN, (68, 22): SIDE},
    "look1_12": {(67, 22): SKIN},
    "look1_13": {(67, 22): SKIN, (68, 22): SHADE},
    "look1_14": {(65, 22): SHADE, (66, 22): SHADE},
    "look1_15": {(65, 20): SKIN, (66, 20): SKIN, (64, 22): SKIN, (65, 22): SKIN, (66, 22): SKIN},
    "look1_16": {(67, 22): SIDE},
    "touch1_15": {(60, 25): SIDE, (61, 25): SIDE},
    "touch1_13": {(57, 25): SKIN},
}
# The small mouth-adjacent shade in the original bowed touch pose continues
# into the jaw. Its cheek has no separate mouth mark.
PALE_EYE_REPLACEMENT = {
    "look1_01": {(55, 16): SIDE, (59, 17): EYE_DARK},
    "touch1_15": {(57, 18): SIDE},
}


def eye_colors():
    reference = reference_palette()
    dark = {c for c in reference if c[3] == 255 and 28 <= c[0] <= 80 and c[0] < c[2] < c[1]}
    warm = {
        c for c in reference
        if c[3] == 255 and 110 <= c[0] <= 229 and c[0] - c[1] >= 10 and c[1] - c[2] >= 3
    }
    assert {SKIN, SHADE, SIDE} <= warm and EYE_DARK in dark
    return dark, warm


def before_image(name):
    path = BEFORE / f"{name}.png"
    if path.is_file():
        return Image.open(path).convert("RGBA")
    if name not in UNUSED:
        # The working master still contains the prior eye and tone layers.
        image = Image.open(ROOT / "refined" / f"{name}.png").convert("RGBA")
    else:
        with Image.open(PREVIOUS.parent / "raw/look1.png") as source:
            sheet = source.convert("RGBA")
        frame = int(name.rsplit("_", 1)[1])
        columns = sheet.width // 128
        x, y = (frame % columns) * 128, (frame // columns) * 128
        image = Image.open(PALETTE_SOURCES[0]).convert("RGBA")
        image.paste(sheet.crop((x + 32, y, x + 91, y + 29)), (32, 0))
    image.save(path)
    return image


def nearest(color, family):
    return min(sorted(family), key=lambda option: sum((a - b)**2 for a, b in zip(option[:3], color[:3])))


def eye_edits(name, before, dark, warm):
    x1, y1, x2, y2 = EYES[name]
    edits = {}
    for y in range(y1, y2):
        for x in range(x1, x2):
            color = before.getpixel((x, y))
            if color[3] == 0 or color in dark or color in warm:
                continue
            r, g, b, alpha = color
            assert alpha == 255
            if r < g and r < 150:
                replacement = nearest(color, dark)
            elif r - g < 13:
                replacement = SHADE if r >= 168 else SIDE
            else:
                replacement = nearest(color, warm)
            edits[x, y] = replacement
    edits.update(PALE_EYE_REPLACEMENT.get(name, {}))
    return {point: color for point, color in edits.items() if color != before.getpixel(point)}


def lid_comparison(after):
    crop = (47, 8, 79, 31)
    width, height = 128, 92
    row = height + 22
    panel = Image.new("RGB", (5 * width, 2 * row), "#182225")
    draw = ImageDraw.Draw(panel)
    with Image.open(PALETTE_SOURCES[0]) as reference:
        base = reference.convert("RGBA")
    for y in (0, row):
        image = base.crop(crop).resize((width, height), Image.Resampling.NEAREST)
        panel.paste(image, (0, y + 20), image)
        draw.text((6, y + 4), "01 reference", fill="white")
    dark, warm = eye_colors()
    for col, name in enumerate(EYELID_SOFTENING, start=1):
        previous = before_image(name)
        for point, color in eye_edits(name, previous, dark, warm).items():
            previous.putpixel(point, color)
        for point, color in MOUTHS.get(name, {}).items():
            previous.putpixel(point, color)
        for y, frame, label in ((0, previous, "before"), (row, after[name], "after")):
            image = frame.crop(crop).resize((width, height), Image.Resampling.NEAREST)
            panel.paste(image, (col * width, y + 20), image)
            draw.text((col * width + 6, y + 4), f"{name} {label}", fill="white")
    panel.save(ROOT / "eyelids_4x.png")


def paint_overlay(path, changes, before):
    overlay = Image.new("RGBA", before.size)
    for point, color in changes.items():
        assert before.getpixel(point)[3] == 255 and color[3] == 255, point
        overlay.putpixel(point, color)
    overlay.save(path)


def sheet(before, after):
    crop = (43, 5, 81, 33)
    width, height = ((crop[2] - crop[0]) * 3, (crop[3] - crop[1]) * 3)
    cell_h = height + 26
    names = list(before)
    canvas = Image.new("RGB", (8 * width, ((len(names) + 3) // 4) * cell_h), "#142023")
    draw = ImageDraw.Draw(canvas)
    for i, name in enumerate(names):
        y = (i // 4) * cell_h
        for j, (frames, label) in enumerate(((before, "before"), (after, "after"))):
            x = (2 * (i % 4) + j) * width
            image = frames[name].crop(crop).resize((width, height), Image.Resampling.NEAREST)
            canvas.paste(image, (x, y + 24), image)
            draw.text((x + 3, y + 5), f"{name} {label}", fill="#e4e9e6")
    canvas.save(ROOT / "heads_3x.png")

    # Show the full inspected eye band and every manually filled mouth pixel.
    audit = Image.new("RGB", (5 * width, ((len(names) + 4) // 5) * cell_h), "#142023")
    marks = ImageDraw.Draw(audit)
    for i, name in enumerate(names):
        x, y = (i % 5) * width, (i // 5) * cell_h
        frame = after[name].crop(crop).resize((width, height), Image.Resampling.NEAREST)
        audit.paste(frame, (x, y + 24), frame)
        marks.text((x + 3, y + 5), name, fill="#e4e9e6")
        ax, ay, bx, by = EYES[name]
        marks.rectangle(
            (x + (ax - crop[0]) * 3, y + 24 + (ay - crop[1]) * 3,
             x + (bx - crop[0]) * 3 - 1, y + 24 + (by - crop[1]) * 3 - 1),
            outline="#efca4d",
        )
        for px, py in MOUTHS.get(name, {}):
            left, top = x + (px - crop[0]) * 3, y + 24 + (py - crop[1]) * 3
            marks.rectangle((left, top, left + 2, top + 2), outline="#f2729d")
    audit.save(ROOT / "face_masks_3x.png")


def main():
    BEFORE.mkdir(exist_ok=True)
    scratch = ROOT.parents[3] / ".delivery_uploads" / "idle_face_cleanup"
    scratch.mkdir(parents=True, exist_ok=True)
    dark, warm = eye_colors()
    before, after, report = {}, {}, {}
    for name in EYES:
        original = before_image(name)
        before[name] = original
        mouth = {point: color for point, color in MOUTHS.get(name, {}).items() if color != original.getpixel(point)}
        eyes = {point: color for point, color in eye_edits(name, original, dark, warm).items() if point not in mouth}
        eyelids = EYELID_SOFTENING.get(name, {})
        for point, color in eyelids.items():
            assert eyes.get(point, original.getpixel(point)) != color, (name, point)
        eyes.update(eyelids)
        paint_overlay(scratch / f"{name}_eyes.png", eyes, original)
        paint_overlay(scratch / f"{name}_mouth.png", mouth, original)
        turn_tones = {
            point: color for point, color in RIGHT_TURN_TONES.get(name, {}).items()
            if (eyes | mouth).get(point, original.getpixel(point)) != color
        }
        paint_overlay(scratch / f"{name}_turn.png", turn_tones, original)
        subprocess.run([
            str(ASEPRITE), "-b", "--script-param", f"root={ROOT.as_posix()}",
            "--script-param", f"scratch={scratch.as_posix()}",
            "--script-param", f"pose={name}", "--script", str(ROOT / "clean_face.lua"),
        ], check=True)
        with Image.open(ROOT / "refined" / f"{name}.png") as output:
            image = output.convert("RGBA")
        after[name] = image
        expected = original.copy()
        for point, color in (eyes | mouth | turn_tones).items():
            expected.putpixel(point, color)
        assert image.tobytes() == expected.tobytes(), name
        found = set(image.crop(EYES[name]).getdata()) - {(0, 0, 0, 0)}
        assert found <= dark | warm, (name, found - dark - warm)
        report[name] = {
            "eye_band": EYES[name],
            "eye_colors_replaced": len(eyes),
            "mouth_pixels_filled": len(mouth),
            "eyelid_softening_pixels": len(eyelids),
            "right_turn_tone_pixels": len(turn_tones),
            "other_pixels_changed": 0,
            "eye_pixels_outside_dark_green_and_warm_skin": 0,
            "included_in_playback": name not in UNUSED,
        }
    sheet(before, after)
    lid_comparison(after)
    (ROOT / "face_cleanup_qa.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Eye-family audit and Aseprite export checks passed on", len(report), "action frames")


if __name__ == "__main__":
    main()
