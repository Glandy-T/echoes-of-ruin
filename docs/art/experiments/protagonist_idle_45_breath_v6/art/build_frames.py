"""Build two delayed-follow four-frame idle breathing loops.

Each source group is copied vertically at most one pixel.  The separate masks
make the two timing choices inspectable and avoid the old whole-sprite bob.
"""
from __future__ import annotations

from itertools import product
from pathlib import Path
import json

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "protagonist_idle_45_breath_r3"
BASE_PATH = SOURCE / "45" / "01.png"
BLINK_PATH = SOURCE / "advisor_blink" / "blink.png"
OUT = ROOT / "art" / "frames"


def make_frame(source: np.ndarray, mode: int, phase: int) -> np.ndarray:
    """Choose neutral or next source row per destination, always in the same column."""
    y, x = np.indices(source.shape[:2])
    below = np.minimum(y + 1, 127)
    # The robe begins beside the neck on row 28. Keep the upper neck in
    # place while the collar comes up from either side.
    neck = (x >= 60) & (x <= 68) & (y <= 27)
    collar = (y >= 27) & (y <= 40) & ~neck
    # Follow the tapered outlines of the forearms. Include the grey edge
    # pixels that shade the skin, while leaving the adjacent skirt in place.
    arm_left_edge = np.interp(y, [40,48,55,60,65,74,76], [55,54,52,50,50,50,49])
    arm_right_edge = np.interp(y, [40,44,50,55,65,70,76],[72,71,73,73,73,72,72])
    arms = ((y >= 40) & (y <= 75) & (x <= arm_left_edge)) | (
        (y >= 42) & (y <= 76) & (x >= arm_right_edge))
    # Stop inside the dress, following the sloped central fold.
    chest = (y >= 40) & (y < 54 + (x - 52) // 4) & ~arms
    offset = np.zeros(y.shape, dtype=bool)
    if phase in (1, 2):
        offset |= collar
        if mode == 0 or phase == 2:
            offset |= chest
    if phase == 2 or (mode == 1 and phase == 3):
        offset |= arms
    if mode == 0 and phase in (2, 3):
        # The topmost hair pixel is on row 3. Include the air over the crown.
        offset |= (y <= 26) | neck
    if mode == 1 and phase in (2, 3):
        # Two tips below the right-hand lock, outside the face and upper neck.
        offset |= (y >= 23) & (y <= 24) & (x >= 69) & (x <= 72)
    return source[np.where(offset, below, y), x]


def make() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    base = np.array(Image.open(BASE_PATH).convert("RGBA"))
    blink = np.array(Image.open(BLINK_PATH).convert("RGBA"))
    assert base.shape == blink.shape == (128, 128, 4)
    assert np.array_equal(base[:, :, 3], blink[:, :, 3])
    palette = {tuple(px) for px in base.reshape(-1, 4)}
    report: dict[str, object] = {
        "source": "../protagonist_idle_45_breath_r3/45/01.png",
        "blink_source": "../protagonist_idle_45_breath_r3/advisor_blink/blink.png",
        "frames": {},
    }
    for mode, phase, closed in product(range(2), range(4), range(2)):
        # Apply identical body timing to the approved closed-eye source.
        image = make_frame(blink if closed else base, mode, phase)
        name = f"{mode}_{phase}_{int(closed)}.png"
        assert {tuple(px) for px in image.reshape(-1, 4)}.issubset(palette)
        Image.fromarray(image).save(OUT / name)
        report["frames"][name] = {
            "mode": "A_head_follow" if mode == 0 else "B_head_locked",
            "phase": phase,
            "blink_closed": bool(closed),
            "max_vertical_group_offset_px": 1,
            "max_horizontal_group_offset_px": 0,
        }
    (ROOT / "art" / "frame_manifest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    make()
