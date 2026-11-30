"""Read back GIF timing and representative decoded pixels.

Pillow is allowed to coalesce consecutive identical GIF frames. Verification
therefore checks duration and visible states rather than packed frame count.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parent
raw = root.parents[3] / ".delivery_uploads" / "protagonist_idle_45_pixellab_v1"
expected = {
    "breath_1x.gif": ((2560, 720), 180 * 50),
    "breath_2x.gif": ((1280, 720), 180 * 50),
    "idle_fidget_1x.gif": ((1280, 720), 300 * 50),
}
for filename, (size, expected_duration) in expected.items():
    image = Image.open(root / filename)
    assert image.size == size, (filename, image.size)
    duration = 0
    states = set()
    for index in range(image.n_frames):
        image.seek(index)
        duration += image.info["duration"]
        states.add(image.convert("RGB").tobytes())
    assert duration == expected_duration, (filename, duration)
    assert len(states) > 1, (filename, "single visible state")

def open_rgb(path):
    with Image.open(path) as source:
        return np.asarray(source.convert("RGB"))

breath = Image.open(root / "breath_1x.gif")
breath.seek(0)
ab_source = np.concatenate([open_rgb(raw / "ab_0_000.png")[::2, ::2], open_rgb(raw / "ab_1_000.png")[::2, ::2]], axis=1)
ab_decoded = np.asarray(breath.convert("RGB"))[::2, ::2]
fidget = Image.open(root / "idle_fidget_1x.gif")
fidget.seek(0)
fidget_source = open_rgb(raw / "fidget_000.png")[::2, ::2]
fidget_decoded = np.asarray(fidget.convert("RGB"))[::2, ::2]

def palette_error(source, decoded):
    delta = np.abs(source.astype(np.int16) - decoded.astype(np.int16))
    return float(delta.mean()), int(delta.max())

ab_mean, ab_max = palette_error(ab_source, ab_decoded)
fidget_mean, fidget_max = palette_error(fidget_source, fidget_decoded)
for label, source, decoded, mean_error in (("A/B", ab_source, ab_decoded, ab_mean), ("fidget", fidget_source, fidget_decoded, fidget_mean)):
    assert source.shape == decoded.shape, (label, source.shape, decoded.shape)
    # GIF palette loss is measurable but bounded; this checks decoded capture
    # alignment rather than claiming RGB identity that a 256-colour format
    # cannot provide for the static 3D room.
    assert mean_error <= 1.0, (label, mean_error)
    assert np.quantile(np.abs(source.astype(np.int16) - decoded.astype(np.int16)), 0.99) <= 12, label

motion = json.loads((root / "gif_motion_qa.json").read_text(encoding="utf-8"))
assert motion["breath_1x"]["max_channel_error_on_motion"] == 0
assert motion["breath_1x"]["max_changed_pixels_merged_per_pose"] == 0
assert motion["idle_fidget_1x"]["max_channel_error_on_motion"] <= 4
assert motion["idle_fidget_1x"]["max_changed_pixels_merged_per_pose"] == 0
print(
    "GIF dimensions, durations, multiple states and decoded static captures verified. "
    f"Palette RGB error: A/B mean {ab_mean:.2f}, max {ab_max}; fidget mean "
    f"{fidget_mean:.2f}, max {fidget_max}. Moving A/B is exact; fidget max error is "
    f"{motion['idle_fidget_1x']['max_channel_error_on_motion']} with no merged pixels."
)
