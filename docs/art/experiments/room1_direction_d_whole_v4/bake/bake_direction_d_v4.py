"""Fresh v4 HDR bake using the vetted v2 UV2 receiver pipeline.

Only the art root, output root and continuous lamp profile change.  The v2
helper remains the authority for UV2 receiver construction and raw/denoised
EXR naming, so every v4 map is directly interchangeable by matching UV2.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import os
import runpy
import shutil
from pathlib import Path


HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
REPO = HERE.parents[4]
OVERRIDES = EXPERIMENT / "art" / "final"
SOURCE_V3_ART = REPO / "docs/art/experiments/room1_direction_d_whole_v3/art/final"
# Deliberately outside v4's published experiment: v4 records only overrides,
# while Blender receives a disposable resolved art overlay.
ART = REPO / ".delivery_uploads" / "room1_direction_d_whole_v4_bake_art"
OUT = HERE / "lighting"
BLEND_OUT = HERE / "room1_direction_d_whole_v4.blend"
LAMP_MAP = HERE / "lamp_segments.json"
V2_SOURCE = REPO / "docs/art/experiments/room1_direction_d_whole_v2/bake/bake_direction_d_v2.py"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scale_reader(payload: dict):
    stations = sorted(payload["stations"], key=lambda item: float(item["loop_m"]))
    xs = [float(item["loop_m"]) for item in stations]
    ys = [float(item["scale"]) for item in stations]
    perimeter = float(payload["perimeter_m"])
    def at(s: float) -> float:
        s %= perimeter
        right = bisect.bisect_right(xs, s)
        if right == 0:
            return ys[0]
        if right >= len(xs):
            return ys[0]
        x0, x1, y0, y1 = xs[right - 1], xs[right], ys[right - 1], ys[right]
        return y0 + (y1 - y0) * ((s - x0) / (x1 - x0))
    return at


def stage_art_overlay() -> None:
    if not SOURCE_V3_ART.is_dir():
        raise RuntimeError("v3 art baseline is missing: " + str(SOURCE_V3_ART))
    # This is an intentionally persistent ignored staging cache.  Overlaying
    # known-complete sources is enough and avoids any recursive cleanup.
    shutil.copytree(SOURCE_V3_ART, ART, dirs_exist_ok=True)
    # Only v4 changes win.  No v3 defaults are copied into the v4 experiment.
    if OVERRIDES.is_dir():
        shutil.copytree(OVERRIDES, ART, dirs_exist_ok=True)


def main() -> None:
    if not LAMP_MAP.is_file():
        raise RuntimeError("Run build_lamp_profile_v4.py first")
    lamp = json.loads(LAMP_MAP.read_text(encoding="utf-8"))
    stage_art_overlay()
    scope = runpy.run_path(str(V2_SOURCE), run_name="direction_d_v4_retained_v2_helpers")
    globals_ = scope["main"].__globals__
    globals_.update({"HERE": HERE, "EXPERIMENT": EXPERIMENT, "ART": ART, "OUT": OUT,
                     "BLEND_OUT": BLEND_OUT, "LAMP_MAP": LAMP_MAP,
                     "BASE_STRENGTH": float(lamp["base_emission_strength"]),
                     "scale_at_loop": scale_reader(lamp)})
    old_require = globals_["require_art"]
    def require_v4_art() -> None:
        old_require()
        missing = [ART / f"wall_{side}_emission.png" for side in ("front", "rear", "left", "right")]
        missing = [path for path in missing if not path.is_file()]
        if missing:
            raise RuntimeError("v4 emission maps missing: " + ", ".join(str(p.relative_to(REPO)) for p in missing))
    globals_["require_art"] = require_v4_art
    old_loader = globals_["load_helpers"]
    def load_v4_helpers():
        helpers, helper_globals = old_loader()
        helper_globals["BASE_STRENGTH"] = float(lamp["base_emission_strength"])
        helper_globals["scale_at_loop"] = globals_["scale_at_loop"]
        return helpers, helper_globals
    globals_["load_helpers"] = load_v4_helpers
    globals_["main"]()
    manifest_path = HERE / "bake_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["schema"] = "room1-direction-d-whole-v4-bake"
    manifest["light_contract"] = lamp["design_contract"]
    manifest["profile_sha256"] = digest(LAMP_MAP)
    manifest["art_overlay"] = {"base": str(SOURCE_V3_ART.relative_to(REPO)).replace("\\", "/"),
                               "overrides": str(OVERRIDES.relative_to(REPO)).replace("\\", "/"),
                               "staging": str(ART.relative_to(REPO)).replace("\\", "/")}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
