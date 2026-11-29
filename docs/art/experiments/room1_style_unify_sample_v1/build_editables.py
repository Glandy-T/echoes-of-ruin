"""Package native PixelLab artwork and reversible finishing deltas in Aseprite."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
ROLES = ("wall", "floor", "lid", "shell_side", "shell_end")


def source_for(role, size):
    filename = "shell" if role in ("shell_side", "shell_end") else role
    source = Image.open(ROOT / "raw" / f"{filename}.png").convert("RGB")
    if role == "shell_side":
        source = source.crop((0, 0, 127, 39))
    elif role == "shell_end":
        source = source.crop((0, 41, 66, 80))
    return source.resize(size, Image.Resampling.NEAREST)


def layer(path, after, mask):
    rgba = np.zeros((*mask.shape, 4), dtype=np.uint8)
    rgba[mask, :3] = after[mask]
    rgba[mask, 3] = 255
    Image.fromarray(rgba).save(path)


def build(executable):
    output = ROOT / "editable"
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for role in ROLES:
            final = Image.open(ROOT / "final" / f"{role}.png").convert("RGB")
            raw = source_for(role, final.size)
            raw.convert("RGBA").save(work / f"{role}_raw.png")
            after = np.asarray(final)
            changed = np.any(np.asarray(raw) != after, axis=2)
            detail = np.zeros(changed.shape, dtype=bool)
            if role == "wall":
                detail[:35] = True
            elif role == "lid":
                detail[96:107, 22:43] = True
            elif role == "shell_end":
                detail[15:29, 19:46] = True
            layer(work / f"{role}_finish.png", after, changed & ~detail)
            layer(work / f"{role}_detail.png", after, changed & detail)
        subprocess.run([executable, "-b", "--script-param", f"work={work.as_posix()}",
                        "--script-param", f"out={output.as_posix()}",
                        "--script", str(ROOT / "build_editables.lua")], check=True)
        for role in ROLES:
            flattened = work / f"{role}_readback.png"
            subprocess.run([executable, "-b", str(output / f"{role}.aseprite"),
                            "--save-as", str(flattened)], check=True)
            expected = np.asarray(Image.open(ROOT / "final" / f"{role}.png").convert("RGBA"))
            actual = np.asarray(Image.open(flattened).convert("RGBA"))
            if not np.array_equal(expected, actual):
                raise RuntimeError(f"{role}: flattened Aseprite master differs from Godot texture")
            print(f"{role}: Aseprite layers flatten pixel-exact")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aseprite", default=os.environ.get("ASEPRITE", "aseprite"))
    build(parser.parse_args().aseprite)
