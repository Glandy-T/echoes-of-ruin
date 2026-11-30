"""Keep the generated garment and hanging arms at their original coordinates.
Hold the approved face and below-hem legs as stationary layers for blink and planting.
"""
from pathlib import Path
from PIL import Image, ImageChops
ROOT = Path(__file__).resolve().parent
base = Image.open(ROOT.parent / "protagonist_idle_45_breath_r3/45/01.png").convert("RGBA")
destination = ROOT / "selected/B"
destination.mkdir(parents=True, exist_ok=True)
frames = []
for index in range(1, 5):
    generated = Image.open(ROOT / f"frames/B1/{index:02}.png").convert("RGBA")
    image = base.copy()
    # No displacement or interpolation. Mask boundaries are the neck and bare legs.
    bounds = (0, 29, 128, 89)
    image.paste(generated.crop(bounds), bounds[:2])
    image.save(destination / f"{index:02}.png")
    frames.append(image)
for before, after in zip(frames, frames[1:]+frames[:1]):
    print("B transition changed pixels", sum(a != b for a,b in zip(before.getdata(), after.getdata())))
