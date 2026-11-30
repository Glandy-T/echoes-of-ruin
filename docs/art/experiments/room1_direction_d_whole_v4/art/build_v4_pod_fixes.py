"""Targeted, zero-generation pod asset corrections for Direction D v4.

The v4 review loader falls back to v3 for every absent relative path.  This
script therefore writes only the three corrected end-nameplates and P12's
moving-cover interior; frozen assets and v3 are never edited.
"""
from pathlib import Path
import json
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
V3 = ROOT.parent.parent / "room1_direction_d_whole_v3" / "art" / "final"
OUT = ROOT / "final"
PODS = OUT / "pods"

PLATE = (164, 182, 189)  # verified against v3 P14/P15/P17 shell-end plates
INK = (44, 62, 69)
GLYPHS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
}


def redraw_plate(pod_id: str) -> None:
    image = Image.open(V3 / "pods" / f"{pod_id}_shell_end.png").convert("RGB")
    draw = ImageDraw.Draw(image)
    # v3's original glyph cell: 19..25 x 12..16. Include its one-pixel rim.
    draw.rectangle((18, 11, 26, 17), fill=PLATE)
    for digit_index, char in enumerate(pod_id[1:]):
        for y, row in enumerate(GLYPHS[char]):
            for x, on in enumerate(row):
                if on == "1":
                    draw.point((19 + digit_index * 4 + x, 12 + y), fill=INK)
    image.save(PODS / f"{pod_id}_shell_end.png")


def clean_p12_lid_interior() -> None:
    source = Image.open(V3 / "P12_lid_interior.png").convert("RGB")
    # No smoothing or geometry change: reduce only incidental micro-colours to
    # a compact, dither-free palette so the 37px/m interior reads as clean
    # armour blocks. The alpha-free moving-cover map stays at its v3 size.
    cleaned = source.quantize(colors=12, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    cleaned.save(OUT / "P12_lid_interior.png")


def main() -> None:
    PODS.mkdir(parents=True, exist_ok=True)
    for pod_id in ("P12", "P16", "P18"):
        redraw_plate(pod_id)
    clean_p12_lid_interior()
    report = {
        "pixel_lab_generations": 0,
        "v3_source_untouched": True,
        "changed_relative_paths": [
            "art/final/pods/P12_shell_end.png",
            "art/final/pods/P16_shell_end.png",
            "art/final/pods/P18_shell_end.png",
            "art/final/P12_lid_interior.png",
        ],
        "plate_reference": "v3 P14/P15/P17 shell_end RGB(164,182,189)",
        "interior_palette_colours": 12,
        "dithering": False,
    }
    (ROOT / "qa_pod_fixes.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
