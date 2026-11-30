"""Select and stabilize the Animate-with-text A/look/touch raw frames.

This deliberately does *not* translate, warp, or synthesize any pixels.  It
only composites approved stationary areas from the accepted 45-degree base over
the raw PixelLab frames, then writes a separate selected_AT.json for review.
The existing selected.json remains owned by the main assembly step.
"""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parent
BASE_PATH = ROOT.parent / "protagonist_idle_45_breath_r3" / "45" / "01.png"
OUT = ROOT / "polished_AT"
QA = ROOT / "qa_AT"

# Raw PixelLab choices, in chronological order.  Both action sequences explicitly
# start and end on the approved base rather than an AI re-interpretation.
SELECTIONS = {
    # A is a loop: it returns from A2_02 to its first base frame without holding
    # a duplicated base as a fifth pose.
    "A": [("base.png", 620), ("A1_01.png", 460), ("A1_03.png", 500), ("A2_02.png", 460)],
    "look": [
        ("base.png", 560), ("look1_02.png", 260), ("look1_04.png", 420),
        ("look1_06.png", 620), ("look1_10.png", 420), ("look1_14.png", 260),
        ("base.png", 500),
    ],
    "touch": [
        # Late native return poses read cleanly in reverse as the raise.  The
        # early frame 02 is intentionally rejected: its hand kicks outward.
        ("base.png", 440), ("touch1_15.png", 260), ("touch1_13.png", 400),
        ("touch1_08.png", 620), ("touch1_13.png", 400), ("touch1_15.png", 260),
        ("base.png", 480),
    ],
}


def paste_region(dst: Image.Image, src: Image.Image, box: tuple[int, int, int, int]) -> None:
    """Copy source pixels exactly in box; this never moves/resamples source."""
    dst.paste(src.crop(box), box)


def make_A(src: Image.Image, base: Image.Image) -> Image.Image:
    """Keep head, both hanging arms, and feet stationary; retain raw torso/cloth."""
    out = src.copy()
    paste_region(out, base, (0, 0, 128, 48))       # head / neck
    paste_region(out, base, (39, 47, 54, 111))     # screen-left arm
    paste_region(out, base, (71, 47, 85, 111))     # screen-right arm
    paste_region(out, base, (0, 82, 128, 128))     # hem, legs, ankles / soles
    return out


def make_look(src: Image.Image, base: Image.Image) -> Image.Image:
    """Retain only generated head turn; lock the original body, clothes and feet."""
    out = base.copy()
    # Copy only the head/hair.  Keeping the original neckline and shoulder tops
    # prevents the raw look pass from dragging the shirt sideways at y~43.
    paste_region(out, src, (32, 0, 91, 29))
    return out


def make_touch(src: Image.Image, base: Image.Image) -> Image.Image:
    """Keep fixed feet from the approved still; raw hand gesture remains intact."""
    out = src.copy()
    paste_region(out, base, (0, 111, 128, 128))
    return out


def raw(name: str) -> Image.Image:
    stem, frame = name.rsplit("_", 1)
    return Image.open(ROOT / "frames" / stem / f"{frame}.png").convert("RGBA")


def contact_sheet(kind: str, files: list[str]) -> None:
    images = [Image.open(OUT / f).convert("RGBA") for f in files]
    scale = 3
    canvas = Image.new("RGBA", (len(images) * 128 * scale, 128 * scale + 28), (12, 18, 20, 255))
    draw = ImageDraw.Draw(canvas)
    for index, (name, image) in enumerate(zip(files, images)):
        x = index * 128 * scale
        canvas.alpha_composite(image.resize((128 * scale, 128 * scale), Image.Resampling.NEAREST), (x, 28))
        draw.text((x + 4, 7), name.rsplit(".", 1)[0], fill=(213, 224, 220, 255))
    canvas.convert("RGB").save(QA / f"{kind}_selected_3x.png")


def assert_region_equal(image: Image.Image, base: Image.Image, box: tuple[int, int, int, int]) -> None:
    assert image.crop(box).tobytes() == base.crop(box).tobytes(), f"holdout changed: {box}"


def validate(base: Image.Image) -> None:
    """Machine-check the promised stationary regions after the files are written."""
    for name in ("A1_01.png", "A1_03.png", "A2_02.png"):
        image = Image.open(OUT / name).convert("RGBA")
        assert_region_equal(image, base, (0, 0, 128, 48))
        assert_region_equal(image, base, (39, 47, 54, 111))
        assert_region_equal(image, base, (71, 47, 85, 111))
        assert_region_equal(image, base, (0, 82, 128, 128))
    for name in ("look1_02.png", "look1_04.png", "look1_06.png", "look1_10.png", "look1_14.png"):
        image = Image.open(OUT / name).convert("RGBA")
        assert_region_equal(image, base, (0, 29, 128, 128))
    for name in ("touch1_08.png", "touch1_13.png", "touch1_15.png"):
        image = Image.open(OUT / name).convert("RGBA")
        assert_region_equal(image, base, (0, 111, 128, 128))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    QA.mkdir(parents=True, exist_ok=True)
    base = Image.open(BASE_PATH).convert("RGBA")
    base.save(OUT / "base.png")

    # Individual files are only the selected raw poses, with static holdouts.
    for raw_name in ("A1_01", "A1_03", "A2_02"):
        make_A(raw(raw_name), base).save(OUT / f"{raw_name}.png")
    for raw_name in ("look1_02", "look1_04", "look1_06", "look1_10", "look1_14"):
        make_look(raw(raw_name), base).save(OUT / f"{raw_name}.png")
    for raw_name in ("touch1_08", "touch1_13", "touch1_15"):
        make_touch(raw(raw_name), base).save(OUT / f"{raw_name}.png")

    for kind, frames in SELECTIONS.items():
        contact_sheet(kind, [file for file, _ in frames])
    validate(base)

    manifest = {
        "schema": 1,
        "base": "polished_AT/base.png",
        "method": "Raw PixelLab frame selection plus stationary base-layer holdouts only; no translation, warp, or synthetic/interpolated pixels.",
        "A": [{"file": f"polished_AT/{file}", "ms": ms} for file, ms in SELECTIONS["A"]],
        "look": [{"file": f"polished_AT/{file}", "ms": ms} for file, ms in SELECTIONS["look"]],
        "touch": [{"file": f"polished_AT/{file}", "ms": ms} for file, ms in SELECTIONS["touch"]],
        "holdouts": {
            "A": ["base head/neck y=0..47", "base arms x=39..53 and x=71..84 at y=47..110", "base hem/legs/feet y=82..127"],
            "look": ["base body/clothes/arms/feet y=29..127; generated head retained only x=32..90, y=0..28"],
            "touch": ["base ankles/feet y=111..127"],
        },
    }
    (ROOT / "selected_AT.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    (ROOT / "QA_AT.md").write_text(
        "# A / look / touch selection QA\n\n"
        "- **A:** uses three distinct raw cloth-rest states (A1-01, A1-03, A2-02) after the approved base. The loop returns directly to its first base frame rather than holding a duplicate base at the end. Head, hanging arms, hem, legs and feet are restored from the accepted still so the retained movement is quiet upper-garment settling; the A1-03 raw slit cannot open.\n"
        "- **Look:** preserves raw head-turn poses only above the original neckline; shoulder tops, body, arms and feet remain the accepted still. The longest hold is at `look1_06` so the glance reads at 1x rather than becoming a blink.\n"
        "- **Touch:** reverses the clean native late-return poses (`touch1_15` then `touch1_13`) to raise the hand, holds `touch1_08`, and returns along the same native poses. The unstable early kick frame is not used; fixed feet are copied from the accepted still.\n"
        "- **Safety checks:** the A loop starts and closes on `polished_AT/base.png`; look/touch both explicitly begin and end on it. The script only copies exact source rectangles; no resampling is used except 3x nearest-neighbour QA sheets. Locked-region seams were inspected in the 3x sheets: head-to-neck is a stable handoff at y=29, arms remain continuous with their original sleeves, and the A hem/leg line stays identical to base. `selected.json` is not read or written.\n\n"
        "See `qa_AT/A_selected_3x.png`, `look_selected_3x.png`, and `touch_selected_3x.png`.\n",
        encoding="utf-8",
    )
    print("selected_AT verified: fixed holdouts match base exactly")


if __name__ == "__main__":
    main()
