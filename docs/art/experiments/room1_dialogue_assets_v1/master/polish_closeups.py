"""Local finishing for PixelLab closeup redraws; nearest-neighbour only."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
INPUT, RAW = EXP / "input", EXP / "raw"
OUT = Path("assets/art/room1_v4/closeups")
OUT.mkdir(parents=True, exist_ok=True)
FONT = "C:/Windows/Fonts/msgothic.ttc"

def base(ident):
    im = Image.open(INPUT / (ident + ".png")).convert("RGBA")
    raw = Image.open(RAW / (ident + ".png")).convert("RGBA")
    assert raw.size == (256, 208), raw.size
    im.alpha_composite(raw, (32, 1))
    return im

def text(im, xy, value, color, size):
    mask = Image.new("L", im.size)
    ImageDraw.Draw(mask).text(xy, value, font=ImageFont.truetype(FONT, size), fill=255)
    mask = mask.point(lambda p: 255 if p >= 80 else 0)
    solid = Image.new("RGBA", im.size, (*color, 255))
    im.alpha_composite(Image.composite(solid, Image.new("RGBA", im.size), mask))

def screen(im, fill, rim):
    d = ImageDraw.Draw(im)
    d.rectangle((83, 76, 241, 140), fill=fill)
    d.line((83, 76, 241, 76), fill=rim, width=2); d.line((83, 76, 83, 140), fill=rim, width=2)
    d.line((83, 140, 241, 140), fill=(6,15,17,255), width=2); d.line((241,76,241,140), fill=(6,15,17,255), width=2)

def p12():
    im = base("pod_p12_panel")
    # Pixen exaggerated the cyan bezel. Restore this one hardware boundary from
    # the accepted v4 guide before applying the project-specific status screen.
    guide = Image.open(INPUT / "pod_p12_panel.png").convert("RGBA")
    im.paste(guide.crop((54,58,264,154)), (54,58))
    # Clear the guide's old placeholder glyphs from the whole recessed display.
    ImageDraw.Draw(im).rectangle((61,72,246,145), fill=(12,31,36,255))
    screen(im, (19,48,55,255), (83,171,180,255)); d = ImageDraw.Draw(im)
    for y, x, c in [(89,228,(33,86,94,255)),(109,215,(29,73,80,255)),(127,198,(26,64,70,255))]: d.rectangle((94,y,x,y+1), fill=c)
    text(im,(94,82),"P12",(179,233,231),9); text(im,(94,96),"グラン",(145,209,208),8); text(im,(94,114),"緊急覚醒完了",(101,171,173),7)
    return im

def p17():
    im = base("pod_p17_panel"); screen(im, (42,12,16,255), (122,33,36,255)); d = ImageDraw.Draw(im)
    for y,x,h,c in [(88,226,2,(113,24,30,255)),(103,206,2,(81,20,25,255)),(117,230,4,(142,29,34,255)),(130,178,2,(79,19,24,255))]: d.rectangle((93,y,x,y+h), fill=c)
    text(im,(94,79),"ERR-17",(220,59,59),9); text(im,(94,94),"CRYO FAULT",(176,41,45),7)
    return im

def glass(ident, red):
    im = base(ident); d = ImageDraw.Draw(im); poly=[(74,24),(205,17),(240,95),(80,104)]
    d.polygon(poly, fill=(43,16,20,255) if red else (9,20,24,255)); d.line(poly+[poly[0]], fill=(95,35,40,255) if red else (26,47,52,255), width=2)
    if red:
        d.ellipse((135,35,163,62), fill=(58,25,27,255)); d.polygon([(119,96),(128,67),(170,67),(188,96)], fill=(54,23,25,255)); d.rectangle((99,88,196,90), fill=(77,29,33,255)); d.rectangle((105,94,185,96), fill=(50,20,23,255))
    else: d.polygon([(91,42),(177,29),(187,32),(100,48)], fill=(14,30,34,255))
    return im

def dark_panel():
    im=base("pod_dark_panel"); screen(im,(4,11,13,255),(20,40,44,255)); ImageDraw.Draw(im).line((97,116,224,116),fill=(8,21,24,255)); return im

outputs={"pod_p12_panel":p12(),"pod_p17_panel":p17(),"pod_dark_panel":dark_panel()}
for ident, im in outputs.items(): im.save(OUT/(ident+".png")); im.save(HERE/(ident+"_final.png"))
