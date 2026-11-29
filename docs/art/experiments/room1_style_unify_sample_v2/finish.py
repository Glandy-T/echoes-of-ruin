"""Finish PixelLab's two native drawings in display RGB and verify the layered masters."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "room1_style_unify_sample_v1"
Y = np.array([.2126, .7152, .0722])


def pixels(path):
    return np.array(Image.open(path).convert("RGB"))


def grade_palette(raw, mask, count):
    colours = raw[mask]
    values = colours @ Y
    centres = np.linspace(values.min(), values.max(), count)
    for _ in range(32):
        groups = np.abs(values[:, None] - centres).argmin(axis=1)
        updated = [values[groups == i].mean() if np.any(groups == i) else c
                   for i, c in enumerate(centres)]
        if np.allclose(updated, centres):
            break
        centres = np.array(updated)
    palette = np.zeros((count, 3), dtype=np.uint8)
    for i in np.unique(groups):
        palette[i] = np.rint(colours[groups == i].mean(axis=0))
    graded = raw.copy()
    graded[mask] = palette[groups]
    return graded


def finish(role, temp):
    raw = pixels(ROOT / "raw" / (role + ".png"))
    target = pixels(OLD / "input" / (role + "_original.png"))
    h, w, _ = raw.shape
    assert (w, h) == (176, 187 if role == "wall" else 176)
    yy = np.arange(h)[:, None]
    if role == "wall":
        mask = (yy >= 31) & (yy < 172) & ((raw @ Y) > 125)
        after = grade_palette(raw, mask, 5)
        # Existing lens joints receive a narrow darker gasket through the lens.
        for col in (53, 88, 157):
            after[15:24, col] = np.maximum(after[15:24, col].astype(int) - 36, 0)
    else:
        mask = np.ones((h, w), dtype=bool)
        after = grade_palette(raw, mask, 5)
    # Adjust only finish colours. Preserve categorical artwork and hard edges.
    adjusted = after.copy()
    for ch in range(3):
        base = after[:, :, ch].astype(float)
        lo, hi = -100.0, 100.0
        for _ in range(20):
            shift = (lo + hi) / 2
            mean = np.where(mask, np.clip(base + shift, 0, 255), base).mean()
            if mean < target[:, :, ch].mean():
                lo = shift
            else:
                hi = shift
        adjusted[:, :, ch] = np.where(mask, np.clip(np.rint(base + shift), 0, 255), base)
    final = ROOT / "final" / (role + "_v2.png")
    Image.fromarray(adjusted).save(final)
    delta = np.dstack((adjusted, (np.any(adjusted != raw, axis=2) * 255).astype(np.uint8)))
    Image.fromarray(delta).save(temp / (role + ".png"))
    return {"native_size": [w,h], "frozen_mean_Yprime": round(float((target @ Y).mean()),3),
            "final_mean_Yprime": round(float((adjusted @ Y).mean()),3),
            "field_colours": int(len(np.unique(adjusted[mask],axis=0))),
            "all_colours": int(len(np.unique(adjusted.reshape(-1,3),axis=0)))}


def main(exe):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        stats = {role: finish(role, work) for role in ["wall","floor"]}
        subprocess.run([exe,"-b","--script-param","root="+ROOT.as_posix(),"--script-param","delta="+work.as_posix(),"--script",str(ROOT/"build_masters.lua")],check=True)
        for role in stats:
            flat = work / (role+"_flat.png")
            subprocess.run([exe,"-b",str(ROOT/"editable"/(role+".aseprite")),"--save-as",str(flat)],check=True)
            assert np.array_equal(pixels(flat),pixels(ROOT/"final"/(role+"_v2.png")))
        (ROOT/"texture_metrics.json").write_text(json.dumps(stats,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--aseprite", default="aseprite")
    main(parser.parse_args().aseprite)
