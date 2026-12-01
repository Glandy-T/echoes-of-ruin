"""Finish PixelLab's straight-on PodDisplay redraws without adding a false bezel."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
GUIDE = EXP / "input" / "panel_reshoot"
RAW = EXP / "raw" / "panel_reshoot"
OUT = Path("assets/art/room1_v4/closeups")
OUT.mkdir(parents=True, exist_ok=True)
FONT = "C:/Windows/Fonts/msgothic.ttc"

def compose(ident):
    guide = Image.open(GUIDE / (ident + ".png")).convert("RGBA")
    raw = Image.open(RAW / (ident + ".png")).convert("RGBA")
    assert guide.size == (320,210) and raw.size == (256,208), (guide.size, raw.size)
    guide.alpha_composite(raw, (32,1))
    return guide

def hard_text(im, xy, value, color, size):
    mask = Image.new("L", im.size)
    ImageDraw.Draw(mask).text(xy, value, font=ImageFont.truetype(FONT,size), fill=255)
    mask = mask.point(lambda p: 255 if p >= 80 else 0)
    im.alpha_composite(Image.composite(Image.new("RGBA", im.size, (*color,255)), Image.new("RGBA", im.size), mask))

p12 = compose("pod_p12_panel")
d = ImageDraw.Draw(p12)
# Tone Pixen's decorative blocks down into the actual screen surface before
# adding status copy; its stray left-edge glyphs are intentionally erased.
veil = Image.new("RGBA", p12.size)
ImageDraw.Draw(veil).rectangle((11,43,309,165), fill=(18,48,54,48))
p12.alpha_composite(veil)
d = ImageDraw.Draw(p12)
d.rectangle((15,54,37,158), fill=(18,48,54,255))
# Screen-native guide lines: no second rectangular screen or invented casing.
d.rectangle((38,83,285,84), fill=(38,102,108,255))
d.rectangle((38,121,271,122), fill=(34,88,95,255))
d.rectangle((38,147,224,148), fill=(29,75,81,255))
hard_text(p12,(38,54),"P12",(206,247,240),16)
hard_text(p12,(38,88),"グラン",(171,226,220),14)
hard_text(p12,(38,124),"緊急覚醒完了",(125,191,188),12)

p17 = compose("pod_p17_panel")
d = ImageDraw.Draw(p17)
# Remove Pixen's stray pseudo-glyphs before applying the canonical fault copy.
d.rectangle((13,70,180,90), fill=(42,12,16,255))
d.rectangle((35,88,277,91), fill=(112,23,29,255))
d.rectangle((35,120,235,123), fill=(86,18,24,255))
d.rectangle((35,143,286,148), fill=(139,28,33,255))
hard_text(p17,(36,53),"ERR-17",(223,57,57),16)
hard_text(p17,(36,95),"CRYO FAULT",(177,39,43),11)

dark = compose("pod_dark_panel")
# A true unpowered display: retain only the native very-low-contrast reflection.
ImageDraw.Draw(dark).line((39,142,282,142), fill=(13,30,34,255), width=1)

for ident, im in {"pod_p12_panel":p12,"pod_p17_panel":p17,"pod_dark_panel":dark}.items():
    im.save(OUT / (ident + ".png"))
    im.save(HERE / (ident + "_final.png"))
