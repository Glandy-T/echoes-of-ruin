"""Assemble 20 Hz Godot captures, retaining the exact RGB of all moving pixels."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

DEST = Path(__file__).resolve().parent
CAP = DEST.parents[3] / ".delivery_uploads/breath_v6_frames"
tracks = json.loads((DEST / "capture.json").read_text())["tracks"]

def frame(trial, i):
    return np.array(Image.open(CAP / f"{trial}_{i:03d}.png").convert("RGB"))

bases = [frame(t, 0) for t in range(2)]
assert all(np.array_equal(bases[0], other) for other in bases[1:])
colors = set()
max_pixels = []
for trial, track in enumerate(tracks):
    assert len(track) == 300
    largest = 0
    for i in range(len(track)):
        a, b = frame(trial, i), bases[trial]
        changed = (a != b).any(axis=2)
        largest = max(largest, int(changed.sum()))
        for pixels in [a[changed], b[changed]]:
            colors.update(map(tuple, np.unique(pixels, axis=0).tolist()))
    max_pixels.append(largest)
assert 0 < len(colors) < 200, (len(colors), max_pixels)
swatch = Image.fromarray(bases[0]).quantize(colors=256-len(colors))
palette = sorted(colors) + [tuple(swatch.getpalette()[i:i+3]) for i in range(0,len(swatch.getpalette()),3)]
palette = list(dict.fromkeys(palette))[:256]
rgb = np.array(palette, dtype="int32")
# Pillow's palette mapper caches 5-bit colours. Exact nearest lookup keeps
# adjacent skin and cloth shades distinct even after GIF indexing.
def indexed(values):
    packed, ids = np.unique(values.reshape(-1,3), axis=0, return_inverse=True)
    idx = ((packed.astype("int32")[:, None, :] - rgb)**2).sum(axis=2).argmin(axis=1)
    out = Image.fromarray(idx[ids].astype("uint8").reshape(values.shape[:2]))
    out.putpalette(rgb.astype("uint8").flatten().tolist())
    return out

durations = []
wide, zoom = [], []
previous = None
# End just before the last return to rest, so the looping GIF joins phase 4 to phase 1.
end = max(i for i in range(1,len(tracks[0])) if tracks[0][i][2:] == "0_0" and tracks[0][i-1][2] == "3")
for i in range(end):
    arrays = [frame(t,i) for t in range(2)]
    strip = np.concatenate(arrays,axis=1)
    if previous is not None and np.array_equal(previous,strip):
        durations[-1] += 50
        continue
    durations.append(50)
    previous = strip
    native = indexed(strip)
    wide.append(native)
    detail = Image.new("P",(2*224,536))
    detail.putpalette(native.getpalette())
    for t in range(2):
        box = (t*320+104,40,t*320+216,308)
        detail.paste(native.crop(box).resize((224,536),Image.Resampling.NEAREST),(t*224,0))
    zoom.append(detail)
for name, frames in [("game_1x",wide),("detail_2x",zoom)]:
    path = DEST / (name+".gif")
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False,disposal=1)
    gif = Image.open(path)
    assert sum((gif.seek(i) or gif.info["duration"]) for i in range(gif.n_frames)) == end*50
# Within each take, measured visible movement must agree with both tracks.
assert all(size > 0 for size in max_pixels)
peak = next(i for i,key in enumerate(tracks[0]) if key.endswith("2_0"))
assert not np.array_equal(frame(0,peak),frame(1,peak))
assert [key[-1] for key in tracks[0]] == [key[-1] for key in tracks[1]]
assert [key[2:] for key in tracks[0]] == [key[2:] for key in tracks[1]]
print("Moving palette colors:", len(colors), "Max changed screen pixels:", max_pixels, "Duration:", sum(durations))

gif = Image.open(DEST / "game_1x.gif")
tick = 0
for j in range(gif.n_frames):
    gif.seek(j)
    decoded = np.array(gif.convert("RGB"))
    if j == 0:
        baseline = decoded.copy()
    for t in range(2):
        raw = frame(t,tick)
        changed = (raw != bases[t]).any(axis=2)
        segment = decoded[:,t*320:(t+1)*320]
        assert np.array_equal((segment != baseline[:,t*320:(t+1)*320]).any(axis=2),changed)
        assert np.array_equal(segment[changed],raw[changed])
    tick += gif.info["duration"] // 50
assert tick == end

# The upper head and foot bands are in the 320x340 game-size crop. Compare
# open-eye states only, so eyelid motion is not counted as head motion.
audit = {}
for t, name in enumerate(("A","B")):
    upper_head = []
    fixed_lower = []
    for phase in range(4):
        i = next(i for i,key in enumerate(tracks[t]) if key == f"{t}_{phase}_0")
        diff = (frame(t,i) != bases[t]).any(axis=2)
        upper_head.append(int(diff[40:82,100:220].sum()))
        fixed_lower.append(int(diff[235:320,100:220].sum()))
    audit[name] = dict(upper_head_changed_output_px=upper_head,
                       lower_legs_and_feet_changed_output_px=fixed_lower)
    assert not any(fixed_lower)
assert audit["A"]["upper_head_changed_output_px"][0:2] == [0,0]
assert all(audit["A"]["upper_head_changed_output_px"][2:])
assert not any(audit["B"]["upper_head_changed_output_px"])
audit["loop_seconds"] = end / 20
audit["cycles"] = sum(tracks[0][i-1][2]=="3" and tracks[0][i][2]=="0" for i in range(1,end+1))
(DEST / "render_qa.json").write_text(json.dumps(audit,indent=2),encoding="utf-8")
