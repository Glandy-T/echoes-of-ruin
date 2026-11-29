"""Measure downloaded sources and rendered evidence without modifying either."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
ART = ROOT.parent
EVIDENCE = ROOT / "evidence"


def sprite_metrics(path):
    rgba = np.asarray(Image.open(path).convert("RGBA"))
    opaque = rgba[:, :, 3] == 255
    height, width = opaque.shape
    padded = np.pad(rgba, ((1, 1), (1, 1), (0, 0)))
    same = np.zeros_like(opaque)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                other = padded[1+dy:1+dy+height, 1+dx:1+dx+width]
                same |= np.all(other == rgba, axis=2)
    count = int(opaque.sum())
    isolated = int((opaque & ~same).sum())
    return dict(opaque=count, colors=len(np.unique(rgba[opaque, :3], axis=0)),
                isolated=isolated, isolated_percent=round(100 * isolated / count, 3))


def rgb(path):
    image = Image.open(path).convert("RGB")
    assert image.size == (1280, 720), path
    return np.asarray(image).astype(int)


def main():
    report = {"sprites": {}, "pairs": {}}
    for path in [ART / "protagonist_idle_45_breath_r3/45/01.png",
                 *sorted((ART / "protagonist_walk_side_r3/cycle12/arm_fix/pass_fix/frames").glob("*.png"))]:
        report["sprites"][str(path.relative_to(ART)).replace("\\", "/")] = sprite_metrics(path)
    for view, pose in [("game_overview", "stand"), ("game_overview", "walk"),
                       ("detail", "stand"), ("detail", "walk"), ("corridor", "stand")]:
        a, b = [rgb(EVIDENCE / f"{view}_{mode}_{pose}.png") for mode in ("baseline", "style")]
        sheet = Image.new("RGB", (2560, 720))
        sheet.paste(Image.fromarray(a.astype(np.uint8)), (0, 0))
        sheet.paste(Image.fromarray(b.astype(np.uint8)), (1280, 0))
        sheet.save(EVIDENCE / f"pair_{view}_{pose}.png")
        if view == "game_overview" and pose == "stand":
            # Include the complete lamp, both panels, the player, floor and P15
            # in a literal crop of the gameplay shot, with no camera change.
            box = (285, 0, 985, 545)
            crop_pair = Image.new("RGB", (1400, 545))
            for index, frame in enumerate((a, b)):
                crop_pair.paste(Image.fromarray(frame.astype(np.uint8)).crop(box), (700*index, 0))
            crop_pair.resize((2800, 1090), Image.Resampling.NEAREST).save(EVIDENCE / "pair_game_crop_2x.png")
        delta = np.max(np.abs(a-b), axis=2)
        assert np.any(delta > 2), f"No visible A/B change in {view}, {pose}"
        fields = {"changed_pixels": int((delta != 0).sum()), "changed_by_more_than_two": int((delta > 2).sum())}
        if view == "corridor":
            for key, frame in [("before", a), ("after", b)]:
                band = frame[-158:]
                colors, counts = np.unique(band.reshape(-1, 3), axis=0, return_counts=True)
                index = np.argmax(counts)
                fields[key + "_lower_22pct_dominant_rgb"] = colors[index].tolist()
                fields[key + "_lower_22pct_dominant_cover"] = round(float(counts[index]) / band.shape[0] / band.shape[1], 4)
        report["pairs"][f"{view}_{pose}"] = fields
    for view in ("game_overview", "detail"):
        for mode in ("baseline", "style"):
            stand = rgb(EVIDENCE / f"{view}_{mode}_stand.png")
            walk = rgb(EVIDENCE / f"{view}_{mode}_walk.png")
            changed = int(np.any(stand != walk, axis=2).sum())
            assert changed > 100, f"Standing and walking frames coincide in {view} {mode}"
            report["pairs"][f"{view}_{mode}_pose_change_pixels"] = changed
    (EVIDENCE / "frame_checks.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
