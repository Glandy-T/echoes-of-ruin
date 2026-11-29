"""Assemble 20 Hz Godot captures, retaining the exact RGB of all moving pixels."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

DEST = Path(__file__).resolve().parent
CAP = DEST.parents[3] / ".delivery_uploads/calm_frames"
tracks = json.loads((DEST / "capture.json").read_text())["tracks"]

def frame(trial, i):
    return np.array(Image.open(CAP / f"{trial}_{i:03d}.png").convert("RGB"))

bases = [frame(t, 0) for t in range(3)]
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
for i in range(300):
    arrays = [frame(t,i) for t in range(3)]
    strip = np.concatenate(arrays,axis=1)
    if previous is not None and np.array_equal(previous,strip):
        durations[-1] += 50
        continue
    durations.append(50)
    previous = strip
    native = indexed(strip)
    wide.append(native)
    detail = Image.new("P",(3*224,536))
    detail.putpalette(native.getpalette())
    for t in range(3):
        box = (t*320+104,40,t*320+216,308)
        detail.paste(native.crop(box).resize((224,536),Image.Resampling.NEAREST),(t*224,0))
    zoom.append(detail)
for name, frames in [("game_1x",wide),("detail_2x",zoom)]:
    path = DEST / (name+".gif")
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False,disposal=1)
    gif = Image.open(path)
    assert sum((gif.seek(i) or gif.info["duration"]) for i in range(gif.n_frames)) == 15000
# Within each take, measured visible movement must agree with the three tracks.
assert len(set(max_pixels)) >= 2
assert [key[-1] for key in tracks[0]] == [key[-1] for key in tracks[1]] == [key[-1] for key in tracks[2]]
print("Moving palette colors:", len(colors), "Max changed screen pixels:", max_pixels, "Duration:", sum(durations))

gif = Image.open(DEST / "game_1x.gif")
tick = 0
for j in range(gif.n_frames):
    gif.seek(j)
    decoded = np.array(gif.convert("RGB"))
    if j == 0:
        baseline = decoded.copy()
    for t in range(3):
        raw = frame(t,tick)
        changed = (raw != bases[t]).any(axis=2)
        segment = decoded[:,t*320:(t+1)*320]
        assert np.array_equal((segment != baseline[:,t*320:(t+1)*320]).any(axis=2),changed)
        assert np.array_equal(segment[changed],raw[changed])
    tick += gif.info["duration"] // 50
assert tick == 300
