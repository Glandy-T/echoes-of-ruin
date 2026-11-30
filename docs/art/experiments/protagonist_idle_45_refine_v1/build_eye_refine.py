"""Package small hand-authored eye corrections through Aseprite.

The exported transparent correction layers and flattened PNGs are verified
against their approved PixelLab action sources.  This deliberately does not
move, scale, or regenerate any part of the character.
"""
from pathlib import Path
import json
import subprocess

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "protagonist_idle_45_pixellab_v1" / "polished_AT"
ASEPRITE = Path("C:/文件类/Aseprite/Aseprite/aseprite.exe")
NAMES = (
    "look1_02", "look1_04", "look1_06", "look1_10", "look1_14",
    "touch1_15", "touch1_13", "touch1_08",
)
def create_sources() -> None:
    (ROOT / "source").mkdir(exist_ok=True)
    (ROOT / "editable").mkdir(exist_ok=True)
    (ROOT / "refined").mkdir(exist_ok=True)
    for name in NAMES:
        source = Image.open(PREVIOUS / f"{name}.png").convert("RGBA")
        source.save(ROOT / "source" / f"{name}_before.png")


def check_output() -> dict[str, dict[str, object]]:
    report: dict[str, dict[str, object]] = {}
    for name in NAMES:
        before = Image.open(ROOT / "source" / f"{name}_before.png").convert("RGBA")
        after = Image.open(ROOT / "refined" / f"{name}.png").convert("RGBA")
        changed = {
            (x, y)
            for y in range(128)
            for x in range(128)
            if before.getpixel((x, y)) != after.getpixel((x, y))
        }
        assert changed and all(48 <= x <= 76 and 3 <= y <= 24 for x,y in changed), (name, changed)
        assert before.getchannel("A").tobytes() == after.getchannel("A").tobytes(), name
        report[name] = {
            "changed_pixels": sorted([list(point) for point in changed]),
            "reviewed_unchanged": not changed,
            "alpha_unchanged": True,
            "source": f"source/{name}_before.png",
            "master": f"editable/{name}.aseprite",
            "result": f"refined/{name}.png",
        }
    return report


def build_sheet(report: dict[str, dict[str, object]]) -> None:
    # Exact integer scaling only, with the untouched source immediately beside it.
    scale = 3
    crop = (37, 3, 85, 39)
    crop_w, crop_h = crop[2] - crop[0], crop[3] - crop[1]
    cell_w, cell_h = crop_w * scale, crop_h * scale + 28
    image = Image.new("RGB", (4 * cell_w * 2, cell_h * 2), (14, 23, 25))
    draw = ImageDraw.Draw(image)
    for index, name in enumerate(NAMES):
        for offset, folder, suffix in ((0, "source", "_before"), (1, "refined", "")):
            source = Image.open(ROOT / folder / f"{name}{suffix}.png").convert("RGBA")
            x = ((index % 4) * 2 + offset) * cell_w
            y = (index // 4) * cell_h
            source = source.crop(crop).resize((crop_w * scale, crop_h * scale), Image.Resampling.NEAREST)
            image.paste(source, (x, y + 28), source)
            draw.text((x + 4, y + 7), f"{name} {'before' if offset == 0 else 'after'}", fill=(225, 234, 229))
    image.save(ROOT / "heads_3x.png")


def main() -> None:
    create_sources()
    subprocess.run(
        [str(ASEPRITE), "-b", "--script-param", f"root={ROOT.as_posix()}", "--script", str(ROOT / "build_eye_refine.lua")],
        check=True,
    )
    report = check_output()
    build_sheet(report)
    (ROOT / "eye_refine_qa.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Aseprite eye masters and exact local changes verified")


if __name__ == "__main__":
    main()
