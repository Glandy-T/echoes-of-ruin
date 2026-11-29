"""Pixel-level acceptance checks for the calm idle source frames."""
from pathlib import Path
import json

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "protagonist_idle_45_breath_r3" / "45" / "01.png"
FRAMES = ROOT / "art" / "frames"


def load(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"))


def main() -> None:
    base = load(SOURCE)
    report = {}
    for path in sorted(FRAMES.glob("*.png")):
        frame = load(path)
        assert frame.shape == base.shape
        alpha_changed = int(np.any(frame[:, :, 3] != base[:, :, 3], axis=0).sum())
        report[path.name] = {
            "alpha_outline_changed_px": alpha_changed,
            "rgb_changed_px": int(np.any(frame != base, axis=2).sum()),
        }
        assert alpha_changed == 0, path
    assert report["0_0_0.png"]["rgb_changed_px"] == 0
    # Closed-eye frames intentionally ignore the optional gaze fidget.
    for breath in range(3):
        a = load(FRAMES / f"{breath}_0_1.png")
        assert np.array_equal(a, load(FRAMES / f"{breath}_1_1.png"))
        assert np.array_equal(a, load(FRAMES / f"{breath}_2_1.png"))
    (ROOT / "art" / "frame_qa.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
