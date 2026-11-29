"""Independently verify frame sampling and anatomical timing for open and closed eyes."""
from pathlib import Path
import json
import numpy as np
from PIL import Image

here = Path(__file__).resolve().parent
reference = here.parent.parent / "protagonist_idle_45_breath_r3"

def read(path):
    return np.array(Image.open(path).convert("RGBA"))

result = {}
for eye, original in enumerate(("45/01.png", "advisor_blink/blink.png")):
    base = read(reference / original)
    up = np.concatenate([base[1:],base[-1:]])
    for mode in range(2):
        for phase in range(4):
            name = f"{mode}_{phase}_{eye}.png"
            image = read(here/"frames"/name)
            same = (image == base).all(axis=2)
            raised = (image == up).all(axis=2)
            # Includes hairline and collar transparency as well as all painted
            # pixels. No new colours, lateral resampling or intermediate rows.
            assert (same | raised).all(), name
            assert same[77:].all(), name
            if phase == 0:
                assert same.all(), name
            head = up if mode == 0 and phase in (2,3) else base
            assert np.array_equal(image[:23],head[:23]), name
            assert np.array_equal(image[23:26,:69],head[23:26,:69]), name
            hands = up if phase == 2 or (mode == 1 and phase == 3) else base
            for cols in (slice(42,50),slice(73,81)):
                assert np.array_equal(image[65:75,cols],hands[65:75,cols]), name
            shoulder = up if phase in (1,2) else base
            assert np.array_equal(image[32:37],shoulder[32:37]),name
            # Transparent pixels inside a solid vertical span would be a cut seam.
            solid = (base[:,:,3] != 0) & (up[:,:,3] != 0)
            assert image[:,:,3][solid].all(), name
            result[name] = {"changed_pixels_against_matching_eye_reference":int((~same).sum()),
                            "nonlocal_samples":0,"changed_pixels_below_row_76":0}
(here/"frame_qa.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print("Sixteen frames verified.")
