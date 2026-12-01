"""Finish corrected PixelLab glass redraws on the exact Godot-camera guides."""
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
GUIDE = EXP / "input" / "glass_reshoot"
RAW = EXP / "raw" / "glass_reshoot"
OUT = Path("assets/art/room1_v4/closeups")
OUT.mkdir(parents=True, exist_ok=True)

def integrate(ident):
    guide = Image.open(GUIDE / (ident + ".png")).convert("RGBA")
    raw = Image.open(RAW / (ident + ".png")).convert("RGBA")
    assert guide.size == (320,210) and raw.size == (256,208), (guide.size,raw.size)
    guide.alpha_composite(raw, (48,1))
    return guide

p17 = integrate("pod_p17_glass")
veil = Image.new("RGBA", p17.size)
d = ImageDraw.Draw(veil, "RGBA")
# Matte-frost treatment is clipped to the actual slanted glass opening.  It is
# a uniform surface-grade only: no stripes cross the silhouette or window.
d.polygon([(65,58),(245,51),(253,138),(58,145)], fill=(78,61,66,78))
p17.alpha_composite(veil)

dark = integrate("pod_dark_glass")
veil = Image.new("RGBA", dark.size)
d = ImageDraw.Draw(veil, "RGBA")
# The inactive pod remains darker and deliberately occupant-free.
d.polygon([(65,58),(245,51),(253,138),(58,145)], fill=(2,9,12,42))
dark.alpha_composite(veil)

for ident, im in {"pod_p17_glass":p17,"pod_dark_glass":dark}.items():
    im.save(OUT / (ident + ".png"))
    im.save(HERE / (ident + "_final.png"))
