"""Compare every encoded pose with its corresponding uncompressed Godot capture."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parent
RAW = ROOT.parents[3] / ".delivery_uploads" / ROOT.name
result = {}
for name in ("breath_1x", "idle_fidget_1x"):
    image = Image.open(ROOT / (name + ".gif"))
    tick = 0
    errors = []
    for i in range(image.n_frames):
        image.seek(i)
        stems = ["ab_0", "ab_1"] if name == "breath_1x" else ["fidget"]
        frames = [np.asarray(Image.open(RAW / f"{stem}_{tick:03}.png").convert("RGB"))[::2, ::2] for stem in stems]
        actual = np.concatenate(frames, axis=1)
        decoded = np.asarray(image.convert("RGB"))[::2, ::2]
        if i == 0:
            base = actual
            first = decoded
        else:
            changed = np.any(actual != base, axis=2)
            if changed.any():
                delta = np.abs(decoded[changed].astype(int) - actual[changed].astype(int))
                errors.append([int(delta.max()), float(delta.mean()), int((changed & np.all(decoded==first,axis=2)).sum())])
        tick += image.info["duration"] // 50
    result[name] = {"duration_s":tick/20,"max_channel_error_on_motion":max(row[0] for row in errors),"worst_pose_mean_error_on_motion":max(row[1] for row in errors),"max_changed_pixels_merged_per_pose":max(row[2] for row in errors)}
    assert tick == (180 if name=="breath_1x" else 300)
(ROOT / "gif_motion_qa.json").write_text(json.dumps(result,indent=2))
print(result)
