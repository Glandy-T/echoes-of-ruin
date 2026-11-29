"""Register the four native PixelLab results and finish the five game UV maps."""
import csv
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
WEIGHTS = np.array([0.2126, 0.7152, 0.0722])
ROLES = ("wall", "floor", "lid", "shell_side", "shell_end")


def read(path):
    return np.array(Image.open(path).convert("RGB"))


def singleton_mask(image):
    h, w = image.shape[:2]
    pad = np.pad(image.astype(int), ((1, 1), (1, 1), (0, 0)), constant_values=-1)
    joined = np.zeros((h, w), dtype=bool)
    for y in range(3):
        for x in range(3):
            if (x, y) != (1, 1):
                joined |= np.all(pad[y:y+h, x:x+w] == image, axis=2)
    return ~joined


def clean(image):
    """Replace isolated texels with the nearest colour from a neighbouring cluster."""
    h, w = image.shape[:2]
    for _ in range(10):
        single = singleton_mask(image)
        if not single.any():
            return image
        for y, x in np.argwhere(single):
            ys, xs = slice(max(y-1, 0), min(y+2, h)), slice(max(x-1, 0), min(x+2, w))
            region = image[ys, xs]
            neighbours = region[~single[ys, xs]]
            if not len(neighbours):
                neighbours = region[np.any(region != image[y, x], axis=2)]
            error = np.sum((neighbours.astype(int) - image[y, x])**2, axis=1)
            image[y, x] = neighbours[error.argmin()]
    raise RuntimeError("Singleton cleanup did not converge")


def number_plate(image, x, y):
    # Keep the surrounding plate and restore the original project's 3x5 digits.
    background = image[y-1, x].copy()
    ink = image.reshape(-1, 3)[(image @ WEIGHTS).argmin()].copy()
    image[y-1:y+6, x-2:x+9] = background
    rows = ["0100111", "1100100", "0100111", "0100001", "1110111"]
    for dy, row in enumerate(rows):
        for dx, value in enumerate(row):
            if value == "1":
                image[y+dy, x+dx] = ink


def candidate(role):
    source = "shell" if role.startswith("shell") else role
    img = Image.open(ROOT / "raw" / (source + ".png")).convert("RGB")
    if role == "shell_side":
        img = img.crop((0, 0, 127, 39))
    elif role == "shell_end":
        img = img.crop((0, 41, 66, 80)).resize((64, 39), Image.Resampling.NEAREST)
    elif role == "lid":
        img = img.resize((64, 127), Image.Resampling.NEAREST)
    a = np.array(img)
    if role == "wall":
        # Repeat only the lens interior at its original height. The seam sits
        # over the joint between the two panels, with the same lens on each side.
        native = a.copy()
        for x in range(176):
            a[15:28, x] = native[15:28, 58 + (x % 52)]
        a[15:28, 87:89] = native[15:28, 50:52]
    if role == "lid":
        number_plate(a, 28, 98)
    elif role == "shell_end":
        number_plate(a, 29, 18)
    return clean(a)


def match_value(a, role, old):
    # Lighten only the lower plinth. Fit the other colour entries to the old
    # median and mean in encoded sRGB, preserving hue and tonal ordering.
    structural_base = np.zeros(a.shape[:2], dtype=bool)
    if role in ("shell_side", "shell_end"):
        structural_base[-4:] = True
    a = a.astype(float)
    if structural_base.any():
        base = a[structural_base]
        a[structural_base] = np.clip(base + 71 - np.median(base @ WEIGHTS), 0, 255)
    target = old @ WEIGHTS
    source = a @ WEIGHTS
    median = np.median(source)
    target_median = np.median(target)
    hi = np.maximum(source - median, 0)
    lo = np.minimum(source - median, 0)
    # Solve mean after clipping with a monotone two-slope palette adjustment.
    best = None
    for upper_slope in (1, 0.9, 1.1, 0.8, 1.2):
        low, high = 0.2, 2.6
        for _ in range(12):
            slope = (low + high) / 2
            mapped = target_median + lo*slope + hi*upper_slope
            delta = mapped - source
            delta[structural_base] = 0
            out = np.rint(np.clip(a + delta[:,:,None], 0, 255)).astype(np.uint8)
            value = out @ WEIGHTS
            mean_error = value.mean() - target.mean()
            score = abs(mean_error) + abs(np.median(value) - target_median) + 0.05*abs(1-upper_slope)
            if best is None or score < best[0]:
                best = (score, out)
            if mean_error > 0:
                low = slope
            else:
                high = slope
    return clean(best[1])


def stats(path, name):
    image = read(path)
    y = image @ WEIGHTS
    dots = int(singleton_mask(image).sum())
    return [name, path.name, image.shape[1], image.shape[0], len(np.unique(image.reshape(-1,3),axis=0)),
            round(y.mean(), 2), round(np.median(y), 2), dots, round(100*dots/y.size, 4)]


def main():
    final = ROOT / "final"
    final.mkdir(exist_ok=True)
    records = [stats(path, path.stem+"_PixelLab_raw") for path in sorted((ROOT/"raw").glob("*.png"))]
    for role in ROLES:
        original = ROOT / "input" / (role+"_original.png")
        a = match_value(candidate(role), role, read(original))
        if role == "floor":
            # Flat ground has a narrow histogram. Balance the two residuals
            # with one code-value adjustment to the entire existing palette.
            a = np.clip(a.astype(int) + 1, 0, 255).astype(np.uint8)
        if role == "shell_end":
            # Preserve the PixelLab end plate's two short existing trim sections
            # as distinct values after the palette correction.
            a[5:7, 10:21] = np.clip(a[5,14].astype(int) + 2, 0, 255)
            a[5:7, 40:51] = np.clip(a[5,44].astype(int) - 2, 0, 255)
            a = clean(a)
        out = final / (role+".png")
        Image.fromarray(a).save(out)
        record = stats(out, role+"_final")
        assert record[7] == 0 and 24 <= record[4] <= 36, record
        records.extend((stats(original, role+"_frozen"), record))
    with (ROOT/"texture_metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["texture","file","width_px","height_px","colors","srgb_luma_mean","srgb_luma_median","isolated_1px_8way","isolated_1px_rate_percent"])
        writer.writerows(records)


if __name__ == "__main__":
    main()
