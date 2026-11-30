"""Create v4's continuous diffuser emission masks from the shared lamp profile.

The existing v3 masks establish the exact 22.5cm channel UV location.  This
script only remaps their non-zero diffuser pixels with the same smooth curve
used by Blender and runtime; it never introduces off segments or black frames.
"""
from __future__ import annotations

import bisect
import json
from pathlib import Path

from PIL import Image


HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
REPO = HERE.parents[4]
SOURCE = REPO / "docs/art/experiments/room1_direction_d_whole_v3/art/final"
OUT = EXPERIMENT / "art" / "final"
PROFILE = HERE / "lamp_segments.json"
X0, X1 = 0.205, 20.795
Z_REAR, Z_FRONT = -9.295, -0.205
LONG, SHORT = X1 - X0, Z_FRONT - Z_REAR
PERIMETER = 2.0 * (LONG + SHORT)


def reader(data: dict):
    stations = sorted(data["stations"], key=lambda row: float(row["loop_m"]))
    xs = [float(row["loop_m"]) for row in stations]
    ys = [float(row["scale"]) for row in stations]
    def at(s: float) -> float:
        s %= PERIMETER
        right = bisect.bisect_right(xs, s)
        if right == 0 or right >= len(xs):
            return ys[0]
        x0, x1, y0, y1 = xs[right - 1], xs[right], ys[right - 1], ys[right]
        return y0 + (y1 - y0) * ((s - x0) / (x1 - x0))
    return at


def loop_at(side: str, u: float) -> float:
    if side == "rear":
        return u * LONG
    if side == "right":
        return LONG + u * SHORT
    if side == "front":
        return LONG + SHORT + (1.0 - u) * LONG
    return 2.0 * LONG + SHORT + (1.0 - u) * SHORT


def build(side: str, at) -> dict:
    source = SOURCE / f"wall_{side}_emission.png"
    if not source.is_file():
        raise RuntimeError(f"Missing v3 alignment source: {source}")
    image = Image.open(source).convert("RGB")
    pixels = image.load()
    # Preserve the established channel footprint and its vertical diffuser/lip
    # treatment, but deliberately remove v3's old along-strip brightness
    # variation.  Along X, the v4 profile is now the single source of truth.
    row_peaks = []
    for y in range(image.height):
        row_peaks.append(max((pixels[x, y][0] for x in range(image.width)), default=0))
    global_peak = max(row_peaks) or 1
    nonzero, minimum, maximum = 0, 255, 0
    for y in range(image.height):
        for x in range(image.width):
            red, green, blue = pixels[x, y]
            if red <= 0:
                continue
            scale = at(loop_at(side, (x + 0.5) / image.width))
            vertical_diffuser = row_peaks[y] / global_peak
            value = max(1, min(255, round(190 * vertical_diffuser * scale)))
            pixels[x, y] = (value, 0, 0)
            nonzero += 1
            minimum, maximum = min(minimum, value), max(maximum, value)
    OUT.mkdir(parents=True, exist_ok=True)
    destination = OUT / source.name
    image.save(destination)
    return {"file": str(destination.relative_to(REPO)).replace("\\", "/"), "size": list(image.size),
            "nonzero_pixels": nonzero, "red_range": [minimum, maximum]}


def main() -> None:
    data = json.loads(PROFILE.read_text(encoding="utf-8"))
    at = reader(data)
    report = {"schema": "room1-direction-d-v4-emission-map-build", "profile": str(PROFILE.relative_to(REPO)).replace("\\", "/"),
              "profile_contract": data["design_contract"], "maps": [build(side, at) for side in ("front", "rear", "left", "right")]}
    (HERE / "emission_map_manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
