"""Measure visible motion and inspect the resting feet in actual v3 captures."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parent
RAW = ROOT.parents[3] / ".delivery_uploads" / ROOT.name
tracks = json.loads((ROOT / "capture.json").read_text())["tracks"]
report = {}
for name, stem in (("A","ab_0"), ("B","ab_1"), ("fidget","fidget")):
    def native(index):
        with Image.open(RAW / f"{stem}_{index:03}.png") as im:
            return np.asarray(im.convert("RGB"))[::2,::2].copy()
    reference = native(0)
    counts, visible = [], {}
    for index, label in enumerate(tracks[name]):
        if label in visible:
            continue
        changed = np.any(native(index) != reference, axis=2)
        yy, xx = np.where(changed)
        assert not len(xx) or (min(xx)>=290 and max(xx)<350 and min(yy)>=110 and max(yy)<246), (name,label)
        visible[label] = int(changed.sum())
        counts.append(visible[label])
    assert max(counts)>0
    report[name]={"native_changed_pixels_by_pose_vs_first":visible}
assert [s.endswith("#blink") for s in tracks["A"]] == [s.endswith("#blink") for s in tracks["B"]]
(ROOT / "render_qa.json").write_text(json.dumps(report,indent=2))
