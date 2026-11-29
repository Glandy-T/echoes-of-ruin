"""Assemble untouched native gameplay frames in v1, v2 soft, v3 order."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent / "evidence"
images = [Image.open(ROOT / f"v{i}.png").convert("RGB") for i in (1, 2, 3)]
assert all(im.size == (1280, 720) for im in images)


def save_row(parts, filename):
    width, height = parts[0].size
    sheet = Image.new("RGB", (width * len(parts), height))
    for i, part in enumerate(parts):
        sheet.paste(part, (width * i, 0))
    sheet.save(ROOT / filename)


save_row(images, "room_v123.png")
# Canonical v1/v2 review crop. Same source pixels, integer enlargement.
detail = [im.crop((285, 0, 985, 545)).resize((1400, 1090), Image.Resampling.NEAREST) for im in images]
save_row(detail, "detail_v123_2x.png")
