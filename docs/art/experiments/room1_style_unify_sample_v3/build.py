"""Draw the approved modular geometry directly on the native texel grid."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parent
Y = (.2126, .7152, .0722)
WALL = dict(left="#d4d6ca", right="#cfd3c6", guard="#c6cbbf", service="#b8c0b5",
            edge="#dee0d4", bevel="#a9b3a8", metal="#677879", groove="#405253",
            channel="#889999", lens="#d7e7eb", lenslip="#b5cbd1", lensframe="#97b1b8")
FLOOR = dict(field="#50646e", next="#536772", lip="#586b75", joint="#404f58",
             channel="#364650", returnlip="#586973", hatch="#495d67")


class Drawing:
    def __init__(self, height, palette):
        self.size = (176, height)
        self.palette = palette
        self.layers = []

    def layer(self, name):
        image = Image.new("RGBA", self.size)
        self.layers.append((name, image))
        self.draw = ImageDraw.Draw(image)

    def box(self, x0, y0, x1, y1, ink):
        self.draw.rectangle((x0, y0, x1, y1), fill=self.palette[ink])

    def edges(self, x0, y0, x1, y1, light, shade):
        self.box(x0, y0, x1 - 1, y0, light)
        self.box(x0, y0 + 1, x0, y1 - 1, light)
        self.box(x0 + 1, y1, x1, y1, shade)
        self.box(x1, y0, x1, y1 - 1, shade)


def wall(palette):
    a = Drawing(187, palette)
    a.layer("Panel fields")
    a.box(0, 0, 175, 186, "left")
    a.box(88, 31, 175, 118, "right")
    a.box(0, 134, 175, 171, "guard")
    a.layer("Panel joints and one-pixel bevels")
    for top, bottom in [(31, 118), (134, 171)]:
        for x0, x1 in [(0, 86), (90, 175)]:
            a.edges(x0, top, x1, bottom, "edge" if top == 31 else "right", "bevel")
        a.box(87, top, 89, bottom, "metal")
        a.box(88, top, 88, bottom, "groove")
    a.layer("Service covers")
    a.box(0, 119, 175, 133, "service")
    a.box(0, 119, 175, 119, "metal")
    a.box(0, 133, 175, 133, "guard")
    for x in (63, 151):
        a.box(x, 120, x, 132, "bevel")
    a.layer("Recessed light and divided lens")
    a.box(0, 0, 175, 30, "service")
    a.box(0, 11, 175, 12, "metal")
    a.box(0, 13, 175, 13, "groove")
    a.box(0, 14, 175, 25, "lenslip")
    a.box(0, 16, 175, 23, "lens")
    for x in (0, 88, 175):
        a.box(x, 14, x, 25, "lensframe")
    a.box(0, 26, 175, 27, "groove")
    a.box(0, 28, 175, 30, "channel")
    a.layer("Metal skirting")
    a.box(0, 172, 175, 186, "metal")
    a.box(0, 172, 175, 172, "groove")
    a.box(0, 173, 175, 173, "channel")
    a.box(88, 174, 88, 185, "groove")
    a.box(0, 186, 175, 186, "groove")
    return a


def floor(palette):
    a = Drawing(176, palette)
    a.layer("Antistatic slabs")
    a.box(0, 0, 175, 175, "field")
    a.box(88, 0, 175, 87, "next")
    a.box(0, 88, 87, 175, "next")
    a.layer("Expansion joints and bevels")
    a.box(87, 0, 87, 175, "joint")
    a.box(88, 0, 88, 175, "lip")
    a.box(0, 87, 175, 87, "joint")
    a.box(0, 88, 175, 88, "lip")
    a.layer("Maintenance channel")
    a.box(0, 119, 175, 120, "channel")
    a.box(0, 121, 175, 121, "returnlip")
    a.layer("Flush access hatch")
    a.edges(10, 143, 31, 164, "hatch", "joint")
    return a


def flatten(drawing):
    image = Image.new("RGBA", drawing.size)
    for _, layer in drawing.layers:
        image.alpha_composite(layer)
    return image


def value(image):
    return sum(w * m for w, m in zip(Y, ImageStat.Stat(image.convert("RGB")).mean))


def build(role, draw, palette, exe, work):
    target = value(Image.open(ROOT.parent / "room1_style_unify_sample_v1/input" / (role + "_original.png")))
    offset = round(target - value(flatten(draw(palette))))
    def tuned(colour):
        return tuple(max(0, min(255, int(colour[i:i+2], 16) + offset)) for i in (1, 3, 5))
    drawing = draw({k: tuned(v) for k,v in palette.items()})
    expected = flatten(drawing)
    names = []
    for i, (name, layer) in enumerate(drawing.layers):
        layer.save(work / (str(i) + ".png"))
        names.append(name)
    master = ROOT/"editable"/(role+"_v3.aseprite")
    command = [exe, "-b", "--script-param", "dir="+work.as_posix(), "--script-param", "layers="+"|".join(names),
               "--script-param", "out="+master.as_posix(), "--script", str(ROOT/"layers.lua")]
    subprocess.run(command, check=True)
    final = ROOT/"final"/(role+"_v3.png")
    subprocess.run([exe,"-b",str(master),"--save-as",str(final)],check=True)
    exported = Image.open(final).convert("RGBA")
    assert exported.size == drawing.size and exported.tobytes() == expected.tobytes()
    return dict(size=drawing.size, layers=names, colours=len(exported.getcolors()), palette_shift=offset,
                frozen_mean_Yprime=round(target,3), final_mean_Yprime=round(value(exported),3))


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--aseprite",default="aseprite")
    args=parser.parse_args()
    for folder in ("editable","final"):
        (ROOT/folder).mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        result={name:build(name,draw,pal,args.aseprite,Path(temp)) for name,draw,pal in
                (("wall",wall,WALL),("floor",floor,FLOOR))}
    (ROOT/"texture_metrics.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
