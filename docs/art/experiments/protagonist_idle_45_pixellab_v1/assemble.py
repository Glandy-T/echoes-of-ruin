"""Assemble bounded-memory GIFs from 640x360 v3 render captures.

The source files are 1280x720 nearest-neighbour enlargements. A/B remains 1x
gameplay pixels. The detail plate crops the character region and enlarges it
exactly two times.
"""
from pathlib import Path
from collections import Counter
from hashlib import blake2b
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
RAW = ROOT.parents[3] / ".delivery_uploads" / "protagonist_idle_45_pixellab_v1"
FPS = 20
AB_COUNT = 180
FIDGET_COUNT = 300


def read(path: Path) -> Image.Image:
    with Image.open(path) as source:
        return source.convert("RGB")


def ab_frame(index: int) -> Image.Image:
    output = Image.new("RGB", (2560, 720))
    output.paste(read(RAW / f"ab_0_{index:03}.png"), (0, 0))
    output.paste(read(RAW / f"ab_1_{index:03}.png"), (1280, 0))
    return output


def detail_frame(index: int) -> Image.Image:
    # Fixed v3 camera framing, including air around the head and feet.
    output = Image.new("RGB", (1280, 720))
    for mode in range(2):
        source = read(RAW / f"ab_{mode}_{index:03}.png")
        crop = source.crop((480, 180, 800, 540)).resize((640, 720), Image.Resampling.NEAREST)
        output.paste(crop, (mode * 640, 0))
    return output


def fidget_frame(index: int) -> Image.Image:
    return read(RAW / f"fidget_{index:03}.png")


def _array(frame: Image.Image) -> np.ndarray:
    return np.asarray(frame, dtype=np.uint8)


def build_palette(frame_factory, count: int) -> np.ndarray:
    """Reserve every RGB colour used by moving pixels before quantizing room art.

    A 3D capture naturally exceeds GIF's 256 colours.  GIF conversion must not
    collapse the few colours that actually animate (eyes, face, cloth and the
    fidgets), though: each changed pixel and its resting counterpart is held
    exactly, while the unchanged room can share the remaining palette slots.
    Frames are still streamed one at a time.
    """
    base = _array(frame_factory(0))
    counts = Counter()
    head_counts = Counter()
    bounds = [base.shape[1], base.shape[0], 0, 0]
    for index in range(1, count):
        current = _array(frame_factory(index))
        changed = np.any(current != base, axis=2)
        if np.any(changed):
            ys, xs = np.where(changed)
            bounds[0] = min(bounds[0], int(xs.min()))
            bounds[1] = min(bounds[1], int(ys.min()))
            bounds[2] = max(bounds[2], int(xs.max()))
            bounds[3] = max(bounds[3], int(ys.max()))
            counts.update(map(tuple, current[changed].tolist()))
            counts.update(map(tuple, base[changed].tolist()))
    # Keep facial/eye colours exact first; remaining slots go to the most
    # frequently changing body colours, leaving room for the static scene.
    head_bottom = bounds[1] + max(1, int((bounds[3] - bounds[1] + 1) * 0.38))
    for index in range(1, count):
        current = _array(frame_factory(index))
        changed = np.any(current != base, axis=2)
        head = changed.copy()
        head[head_bottom + 1:, :] = False
        if np.any(head):
            head_counts.update(map(tuple, current[head].tolist()))
            head_counts.update(map(tuple, base[head].tolist()))
    reserved = list(head_counts)
    max_reserved = 230
    if len(reserved) > max_reserved:
        reserved = [colour for colour, _ in head_counts.most_common(max_reserved)]
    else:
        chosen = set(reserved)
        for colour, _ in counts.most_common():
            if colour not in chosen:
                reserved.append(colour)
                chosen.add(colour)
            if len(reserved) == max_reserved:
                break
    remaining = 256 - len(reserved)
    swatch = Image.fromarray(base).quantize(colors=remaining, method=Image.Quantize.MEDIANCUT)
    colours = reserved
    for offset in range(0, len(swatch.getpalette()), 3):
        colour = tuple(swatch.getpalette()[offset:offset + 3])
        if colour not in colours:
            colours.append(colour)
        if len(colours) == 256:
            break
    return np.asarray(colours, dtype=np.int32)


def _nearest_indices(values: np.ndarray, palette: np.ndarray) -> np.ndarray:
    """Map RGB values through the actual palette, not Pillow's 5-bit cache."""
    packed, inverse = np.unique(values.reshape(-1, 3), axis=0, return_inverse=True)
    nearest = ((packed.astype(np.int32)[:, None, :] - palette[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
    return nearest[inverse].astype(np.uint8).reshape(values.shape[:2])


def _palette_image(indices: np.ndarray, palette: np.ndarray) -> Image.Image:
    output = Image.fromarray(indices, "P")
    output.putpalette(palette.astype(np.uint8).flatten().tolist())
    return output


def write_gif(name: str, frame_factory, count: int) -> None:
    palette = build_palette(frame_factory, count)
    base = _array(frame_factory(0))
    base_indices = _nearest_indices(base, palette)
    cache = {}
    def mapped(index: int) -> Image.Image:
        current = _array(frame_factory(index))
        key = blake2b(current, digest_size=12).digest()
        if key in cache:
            return cache[key]
        changed = np.any(current != base, axis=2)
        if not np.any(changed):
            output = _palette_image(base_indices, palette)
            cache[key] = output
            return output
        indices = base_indices.copy()
        # Room pixels are identical to the first capture.  Only the small
        # moving region needs a new nearest-colour lookup per frame.
        packed, inverse = np.unique(current[changed], axis=0, return_inverse=True)
        nearest = ((packed.astype(np.int32)[:, None, :] - palette[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        indices[changed] = nearest[inverse].astype(np.uint8)
        output = _palette_image(indices, palette)
        cache[key] = output
        return output
    first = mapped(0)
    tail = (mapped(index) for index in range(1, count))
    first.save(ROOT / name, save_all=True, append_images=tail, duration=1000 // FPS, loop=0, optimize=False, disposal=1)


for candidate in (RAW / "ab_0_000.png", RAW / "fidget_000.png"):
    assert candidate.is_file(), f"Missing capture: {candidate}"
write_gif("breath_1x.gif", ab_frame, AB_COUNT)
write_gif("breath_2x.gif", detail_frame, AB_COUNT)
write_gif("idle_fidget_1x.gif", fidget_frame, FIDGET_COUNT)
print(f"Assembled {AB_COUNT} A/B frames and {FIDGET_COUNT} full-idle frames at {FPS} fps.")
