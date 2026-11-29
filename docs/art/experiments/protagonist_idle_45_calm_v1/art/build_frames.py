"""Build the non-moving-outline idle states from the approved 45 degree frame.

All edits are palette swaps inside the existing alpha silhouette.  This is a
deliberately small source file so the trial can later be reproduced in
Aseprite by following the same pixel-coordinate lists.
"""
from __future__ import annotations

from itertools import product
from pathlib import Path
import json

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT.parent / "protagonist_idle_45_breath_r3"
BASE_PATH = SOURCE_ROOT / "45" / "01.png"
BLINK_PATH = SOURCE_ROOT / "advisor_blink" / "blink.png"
OUT = ROOT / "art" / "frames"

# Internal warm-white gown pixels.  One low-frequency phase changes only the
# crease/body-plane read.  No coordinate touches a transparent pixel.
BREATH = {
    0: (),
    1: ((61, 42), (62, 73), (63, 74)),
    2: ((60, 41), (61, 42), (62, 43), (61, 72), (62, 73), (63, 74)),
}

# C's one-off fidget is a short lowered gaze.  The two edits use adjacent
# existing skin/shadow colours already present in the face.  State 1 is the
# glance, state 2 is the return hold.  The head itself never moves.
GLANCE = {
    0: (),
    1: ((57, 18), (57, 19)),
    2: ((56, 18), (57, 18), (56, 19), (57, 19)),
}


def recolour_breath(image: np.ndarray, phase: int) -> None:
    # Swap between the approved warm gown midtone and its existing shadow.
    shadow = np.array((189, 181, 163, 255), dtype=np.uint8)
    for x, y in BREATH[phase]:
        assert image[y, x, 3] == 255
        image[y, x] = shadow


def recolour_glance(image: np.ndarray, state: int) -> None:
    if not GLANCE[state]:
        return
    # A quiet downcast eye. State 1 moves the central pupil/lash one row down.
    # State 2 includes its neighbouring eyelid pixel, then returns to state 0.
    lash = image[18, 57].copy()
    upper_lid = image[18, 56].copy()
    skin = image[19, 58].copy()
    assert lash[3] == 255 and upper_lid[3] == 255 and skin[3] == 255
    image[18, 57] = upper_lid
    image[19, 57] = lash
    if state == 2:
        image[18, 56] = skin
        image[19, 56] = lash


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    base = np.array(Image.open(BASE_PATH).convert("RGBA"))
    blink = np.array(Image.open(BLINK_PATH).convert("RGBA"))
    assert base.shape == blink.shape == (128, 128, 4)
    assert np.array_equal(base[:, :, 3], blink[:, :, 3])
    original_palette = {tuple(pixel) for pixel in base.reshape(-1, 4)}
    manifest = {
        "source": "../protagonist_idle_45_breath_r3/45/01.png",
        "blink_source": "../protagonist_idle_45_breath_r3/advisor_blink/blink.png",
        "frames": {},
    }
    for breath, glance, closed in product(range(3), range(3), range(2)):
        image = (blink if closed else base).copy()
        recolour_breath(image, breath)
        # The approved closed-eye frame remains authoritative while blinking.
        # Fidget variants resume only after the eye has reopened.
        if not closed:
            recolour_glance(image, glance)
        assert np.array_equal(image[:, :, 3], base[:, :, 3])
        assert {tuple(pixel) for pixel in image.reshape(-1, 4)}.issubset(original_palette)
        name = f"{breath}_{glance}_{closed}.png"
        Image.fromarray(image).save(OUT / name)
        manifest["frames"][name] = {
            "breath_phase": breath,
            "glance_state": glance,
            "blink_closed": bool(closed),
            "alpha_outline_changed_px": 0,
        }
    (ROOT / "art" / "frame_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    build()
