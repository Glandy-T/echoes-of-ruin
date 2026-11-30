"""Package small hand-authored eye corrections through Aseprite.

The exported transparent correction layers and flattened PNGs are verified
against their approved PixelLab action sources.  This deliberately does not
move, scale, or regenerate any part of the character.
"""
from pathlib import Path
import argparse
import json
import shutil
import subprocess

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "protagonist_idle_45_pixellab_v1" / "polished_AT"
ASEPRITE = Path("C:/文件类/Aseprite/Aseprite/aseprite.exe")
TRANSITIONS = (1, 3, 7, 8, 9, 12, 16)
NAMES = tuple(f"look1_{n:02}" for n in (1,2,3,4,6,7,8,9,10,12,14,16)) + (
    "touch1_15", "touch1_13", "touch1_08",
)
EXISTING = (
    "look1_02", "look1_04", "look1_06", "look1_10", "look1_14",
    "touch1_15", "touch1_13", "touch1_08",
)

# Each entry is the complete hand-labelled visible eyelid/eye cluster.  The
# character turns far enough in these frames that only the near eye is exposed;
# the other eye lies under the fringe or behind the nose line.  It is still
# recorded per frame rather than guessed with a mirrored draw-over.
EYE_MASKS = {
    "look1_01": [(55, 17), (56, 17), (57, 17), (56, 18), (60, 17), (61, 17), (62, 17), (61, 18)],
    "look1_03": [(54, 16), (55, 16), (56, 16), (55, 17)],
    "look1_07": [(55, 17), (56, 17), (57, 17), (56, 18), (60, 17), (61, 17), (62, 17), (61, 18)],
    "look1_08": [(55, 17), (56, 17), (57, 17), (56, 18), (61, 17), (62, 17), (63, 17), (62, 18)],
    "look1_09": [(58, 17), (59, 17), (60, 17), (59, 18), (65, 16), (66, 17), (67, 17)],
    "look1_12": [(57, 17), (58, 17), (59, 17), (59, 18), (62, 17), (63, 17), (64, 17), (63, 18), (68, 17), (69, 17)],
    "look1_16": [(56, 17), (57, 17), (58, 17), (57, 18), (63, 17), (64, 17), (65, 17), (64, 18)],

    "look1_02": [(55, 16), (56, 16), (57, 16), (58, 15), (58, 16), (56, 17), (57, 17)],
    "look1_04": [(53, 16), (54, 16), (55, 16), (54, 17)],
    "look1_06": [(54, 16), (55, 16), (56, 15), (56, 16), (55, 17)],
    "look1_10": [(61, 17), (62, 17), (63, 17), (62, 18), (63, 18), (68, 17), (68, 18)],
    "look1_14": [(61, 17), (62, 17), (63, 17), (62, 18), (63, 18), (68, 17), (68, 18)],
    "touch1_15": [(55, 16), (56, 16), (57, 16), (58, 16), (56, 17), (57, 17), (58, 17), (61, 17), (62, 17), (63, 17), (64, 17), (61, 18), (62, 18), (63, 18)],
    "touch1_13": [(59, 21), (60, 21), (61, 21), (62, 21), (61, 22), (62, 22)],
    "touch1_08": [(60, 20), (61, 20), (62, 20), (63, 20), (61, 21), (62, 21)],
}
# Full audit halos include the upper/lower eyelid edge and the small adjacent
# face zone where the prior pass left pale PixelLab eye-white fragments.
HALOS = {
    "look1_02": (53, 14, 60, 20), "look1_04": (51, 14, 58, 20),
    "look1_06": (52, 14, 59, 20), "look1_10": (59, 15, 66, 21),
    "look1_14": (59, 15, 66, 21), "touch1_15": (59, 15, 67, 21),
    "touch1_13": (57, 19, 64, 25), "touch1_08": (58, 18, 65, 24),
}
EYE_STRIPS = {
    "look1_01": (52, 14, 65, 20),
    "look1_03": (50, 14, 61, 20),
    "look1_07": (52, 14, 65, 20),
    "look1_08": (52, 14, 66, 20),
    "look1_09": (53, 14, 69, 20),
    "look1_12": (53, 14, 71, 20),
    "look1_16": (52, 14, 69, 20),

    # Half-open bounds; each equals the Lua inclusive strip exactly.
    "look1_02": (52, 14, 61, 20), "look1_04": (50, 14, 59, 20),
    "look1_06": (51, 14, 60, 20), "look1_10": (53, 15, 69, 21),
    "look1_14": (52, 15, 69, 21), "touch1_15": (53, 15, 67, 21),
    "touch1_13": (56, 19, 65, 25), "touch1_08": (56, 18, 66, 24),
}
CHEEK_SAMPLES = {
    "look1_01": (59, 21),
    "look1_03": (55, 20),
    "look1_07": (60, 21),
    "look1_08": (60, 21),
    "look1_09": (62, 21),
    "look1_12": (64, 21),
    "look1_16": (61, 21),

    "look1_02": (55, 19), "look1_04": (54, 19), "look1_06": (55, 19),
    "look1_10": (61, 19), "look1_14": (61, 19), "touch1_15": (59, 19),
    "touch1_13": (59, 22), "touch1_08": (59, 22),
}
PALETTE_SOURCES = (
    ROOT.parent / "protagonist_idle_45_breath_r3" / "45" / "01.png",
    ROOT.parent / "protagonist_side_eye_v4" / "side.png",
)
CALM_EYE_COLOURS = {
    (74, 85, 80, 255), (111, 99, 93, 255),
    (127, 107, 104, 255), (153, 128, 123, 255),
}
def create_sources() -> None:
    (ROOT / "source").mkdir(exist_ok=True)
    (ROOT / "editable").mkdir(exist_ok=True)
    (ROOT / "refined").mkdir(exist_ok=True)
    for name in EXISTING:
        source = Image.open(PREVIOUS / f"{name}.png").convert("RGBA")
        source.save(ROOT / "source" / f"{name}_before.png")
    sheet = Image.open(PREVIOUS.parent / "raw/look1.png").convert("RGBA")
    base = Image.open(PALETTE_SOURCES[0]).convert("RGBA")
    assert sheet.width % 128 == 0 and sheet.height % 128 == 0
    columns = sheet.width // 128
    for frame in TRANSITIONS:
        left, top = (frame % columns) * 128, (frame // columns) * 128
        native = sheet.crop((left, top, left + 128, top + 128))
        source = base.copy()
        head = (32, 0, 91, 29)
        source.paste(native.crop(head), head[:2])
        source.save(ROOT / "source" / f"look1_{frame:02}_before.png")


def snapshot_previous_refine() -> None:
    """Freeze the previously approved refine export once, before rewriting it."""
    destination = ROOT / "previous_refine"
    if destination.exists():
        return
    destination.mkdir()
    for name in EXISTING:
        shutil.copy2(ROOT / "refined" / f"{name}.png", destination / f"{name}.png")


def reference_palette() -> set[tuple[int, int, int, int]]:
    colours: set[tuple[int, int, int, int]] = set()
    for source in PALETTE_SOURCES:
        colours.update(Image.open(source).convert("RGBA").getdata())
    return colours


def rec709_luma(colour: tuple[int, int, int, int]) -> float:
    r, g, b, _ = colour
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def check_output() -> dict[str, dict[str, object]]:
    report: dict[str, dict[str, object]] = {}
    approved = reference_palette()
    for name in NAMES:
        before = Image.open(ROOT / "source" / f"{name}_before.png").convert("RGBA")
        after = Image.open(ROOT / "refined" / f"{name}.png").convert("RGBA")
        changed = {
            (x, y)
            for y in range(128)
            for x in range(128)
            if before.getpixel((x, y)) != after.getpixel((x, y))
        }
        assert changed and all(y < 29 for x,y in changed), (name, changed)
        if name not in EXISTING:
            with Image.open(PALETTE_SOURCES[0]) as base:
                assert after.crop((0,29,128,128)).tobytes() == base.convert("RGBA").crop((0,29,128,128)).tobytes()
        assert before.getchannel("A").tobytes() == after.getchannel("A").tobytes(), name
        eye_colours = {after.getpixel(point) for point in EYE_MASKS[name]}
        assert eye_colours.issubset(approved), (name, eye_colours - approved)
        assert eye_colours.issubset(CALM_EYE_COLOURS), (name, eye_colours)
        strip = EYE_STRIPS[name]
        strip_colours = {
            after.getpixel((x, y))
            for y in range(strip[1], strip[3])
            for x in range(strip[0], strip[2])
            if after.getpixel((x, y))[3] == 255
        }
        assert strip_colours.issubset(approved), (name, strip_colours - approved)
        # Eye-white failures can be warm (for example 236,206,174) rather
        # than literal white, so audit the entire hand-labelled strip against
        # that frame's normal cheek luminance in Rec.709 space.
        cheek_luma = rec709_luma(after.getpixel(CHEEK_SAMPLES[name]))
        allowed_luma = cheek_luma
        bright_residue = [
            [x, y, list(after.getpixel((x, y))), round(rec709_luma(after.getpixel((x, y))), 3)]
            for y in range(strip[1], strip[3])
            for x in range(strip[0], strip[2])
            if after.getpixel((x, y))[3] == 255 and rec709_luma(after.getpixel((x, y))) > allowed_luma
        ]
        assert not bright_residue, (name, "bright eye-band residue", bright_residue)
        report[name] = {
            "changed_pixels": sorted([list(point) for point in changed]),
            "reviewed_unchanged": not changed,
            "alpha_unchanged": True,
            "source": f"source/{name}_before.png",
            "master": f"editable/{name}.aseprite",
            "result": f"refined/{name}.png",
            "visible_eye_mask": [list(point) for point in EYE_MASKS[name]],
            "full_eye_strip": list(strip),
            "full_eye_strip_uses_two_reference_palette": True,
            "far_eye": "occluded by fringe or turn angle; no fabricated mirrored eye",
            "cheek_sample": list(CHEEK_SAMPLES[name]),
            "cheek_rec709_luma": round(cheek_luma, 3),
            "eye_band_max_allowed_rec709_luma": round(allowed_luma, 3),
            "offending_bright_eye_band_pixels": 0,
            "eye_colours_from_approved_palette": True,
        }
    return report


def build_sheet(report: dict[str, dict[str, object]]) -> None:
    # Exact integer scaling only, comparing the prior refine snapshot with v2.
    scale = 3
    crop = (37, 3, 85, 39)
    crop_w, crop_h = crop[2] - crop[0], crop[3] - crop[1]
    cell_w, cell_h = crop_w * scale, crop_h * scale + 28
    image = Image.new("RGB", (4 * cell_w * 2, cell_h * ((len(NAMES) + 3) // 4)), (14, 23, 25))
    draw = ImageDraw.Draw(image)
    for index, name in enumerate(NAMES):
        for offset, folder, suffix, label in ((0, "previous_refine", "", "v1"), (1, "refined", "", "v2")):
            if offset == 0 and name not in EXISTING:
                folder, suffix, label = "source", "_before", "raw"
            source = Image.open(ROOT / folder / f"{name}{suffix}.png").convert("RGBA")
            x = ((index % 4) * 2 + offset) * cell_w
            y = (index // 4) * cell_h
            source = source.crop(crop).resize((crop_w * scale, crop_h * scale), Image.Resampling.NEAREST)
            image.paste(source, (x, y + 28), source)
            draw.text((x + 4, y + 7), f"{name} {label}", fill=(225, 234, 229))
    image.save(ROOT / "heads_3x.png")


def build_mask_sheet() -> None:
    """Show every hand-labelled eye mask over the final pixels at 3x."""
    scale, crop = 3, (37, 3, 85, 39)
    width, height = (crop[2] - crop[0]) * scale, (crop[3] - crop[1]) * scale
    image = Image.new("RGB", (4 * width, ((len(NAMES) + 3) // 4) * (height + 24)), (14, 23, 25))
    draw = ImageDraw.Draw(image)
    for index, name in enumerate(NAMES):
        frame = Image.open(ROOT / "refined" / f"{name}.png").convert("RGBA")
        x, y = (index % 4) * width, (index // 4) * (height + 24)
        crop_image = frame.crop(crop).resize((width, height), Image.Resampling.NEAREST).convert("RGB")
        image.paste(crop_image, (x, y + 24))
        draw.text((x + 4, y + 5), f"{name} full strip + eyelid", fill=(225, 234, 229))
        sx1, sy1, sx2, sy2 = EYE_STRIPS[name]
        draw.rectangle(
            (
                x + (sx1 - crop[0]) * scale,
                y + 24 + (sy1 - crop[1]) * scale,
                x + (sx2 - crop[0]) * scale - 1,
                y + 24 + (sy2 - crop[1]) * scale - 1,
            ),
            outline=(240, 204, 71),
        )
        for point_x, point_y in EYE_MASKS[name]:
            px, py = x + (point_x - crop[0]) * scale, y + 24 + (point_y - crop[1]) * scale
            draw.rectangle((px, py, px + scale - 1, py + scale - 1), outline=(245, 87, 171))
    image.save(ROOT / "eye_masks_3x.png")


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--transitions-only", action="store_true")
    transitions_only = args.parse_args().transitions_only
    snapshot_previous_refine()
    create_sources()
    subprocess.run(
        [str(ASEPRITE), "-b", "--script-param", f"root={ROOT.as_posix()}", "--script-param", f"transitions_only={str(transitions_only).lower()}", "--script", str(ROOT / "build_eye_refine.lua")],
        check=True,
    )
    report = check_output()
    build_sheet(report)
    build_mask_sheet()
    (ROOT / "eye_refine_qa.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Aseprite eye masters and exact local changes verified")


if __name__ == "__main__":
    main()
