"""Reject a selection that would break the stated PixelLab-only motion contract."""
from pathlib import Path
import json
from PIL import Image

root = Path(__file__).resolve().parent
manifest = json.loads((root / "selected.json").read_text(encoding="utf-8"))
base = Image.open(root / manifest["base"]).convert("RGBA")
blink = Image.open(root / manifest["blink"]).convert("RGBA")
assert base.size == blink.size == (128, 128)
assert sum(a != b for a, b in zip(base.getdata(), blink.getdata())) == 9

for name in ("A", "B", "look", "touch"):
    frames = manifest[name]
    assert frames, f"No selected {name} frames"
    for frame in frames:
        path = root / frame["file"]
        image = Image.open(path).convert("RGBA")
        assert image.size == base.size, path
        assert int(frame["ms"]) > 0, frame
    if name in ("look", "touch"):
        assert Image.open(root / frames[0]["file"]).convert("RGBA").tobytes() == base.tobytes(), name
        assert Image.open(root / frames[-1]["file"]).convert("RGBA").tobytes() == base.tobytes(), name
assert len(manifest["A"]) == len(manifest["B"]) == 4
print("PixelLab selection and exact fidget endpoints verified.")

# The approved eyes must land on the same face; foot colour and silhouette stay planted.
sole_box = (0, 111, 128, 128)
face_box = (0, 0, 128, 28)
for name in ("A", "B", "look", "touch"):
    pixels = set()
    for entry in manifest[name]:
        image = Image.open(root / entry["file"]).convert("RGBA")
        assert image.crop(sole_box).tobytes() == base.crop(sole_box).tobytes(), entry
        if name in ("A", "B"):
            assert image.crop(face_box).tobytes() == base.crop(face_box).tobytes(), entry
            pixels.add(image.tobytes())
        if name == "look":
            assert image.crop((0, 29, 128, 128)).tobytes() == base.crop((0, 29, 128, 128)).tobytes(), entry
    if name in ("A", "B"):
        assert len(pixels) == 4, name
